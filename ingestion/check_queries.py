"""Run Q1-Q6, check presentation figures, and save results for screenshots."""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path
from statistics import median

from clickhouse_connect.driver.exceptions import ClickHouseError
from dotenv import load_dotenv

from load_clickhouse import DATABASE, get_client

BASE_DIR = Path(__file__).resolve().parent
QUERY_FILE = BASE_DIR.parent / "analytical_queries.sql"
OUTPUT_FILE = BASE_DIR / "data" / "query_results.html"


def get_queries() -> list[str]:
    sql = QUERY_FILE.read_text(encoding="utf-8")
    sql = re.sub(r"(?m)^\s*--[^\n]*(?:\n|$)", "", sql)
    return [
        query.strip()
        for query in sql.split(";")
        if query.strip() and not query.strip().upper().startswith("USE ")
    ]


def rows(result: object) -> list[dict[str, object]]:
    return [dict(zip(result.column_names, row, strict=True)) for row in result.result_rows]


def main() -> int:
    load_dotenv(BASE_DIR.parent / ".env")
    client = None
    try:
        queries = get_queries()
        if len(queries) != 6:
            raise ValueError(f"Expected 6 queries, found {len(queries)}")

        client = get_client()
        results = {f"Q{i}": client.query(query) for i, query in enumerate(queries, 1)}
        q1, q2, q3, q4, q5, q6 = [rows(results[f"Q{i}"]) for i in range(1, 7)]
        checks: list[tuple[str, object, str, bool]] = []

        def near(label: str, actual: object, expected: float, tolerance: float) -> None:
            passed = actual is not None and abs(float(actual) - expected) <= tolerance
            checks.append((label, actual if actual is not None else "missing", str(expected), passed))

        def truth(label: str, passed: bool) -> None:
            checks.append((label, passed, "True", passed))

        year_rows = [row for row in q1 if int(row["rok"]) == 2013]
        revenue_2013 = sum(float(row["przychod_calkowity"]) for row in year_rows)
        revenue_2012 = sum(float(row["przychod_calkowity"]) for row in q1 if int(row["rok"]) == 2012)
        near("Q1: 2013 revenue", revenue_2013, 43_600_000, 300_000)
        truth("Q1: 2013 is strongest year", revenue_2013 > revenue_2012)
        for channel, expected, tolerance in (("Online", 750, 150), ("Offline / B2B", 20_000, 3_000)):
            channel_rows = [row for row in year_rows if row["kanal_sprzedazy"] == channel]
            orders = sum(int(row["liczba_zamowien"]) for row in channel_rows)
            revenue = sum(float(row["przychod_calkowity"]) for row in channel_rows)
            near(f"Q1: average order {channel}", revenue / orders if orders else None, expected, tolerance)

        groups = {(row["kategoria"], row["polka_cenowa"]): row for row in q2}
        bikes, accessories = groups.get(("Bikes", "Expensive")), groups.get(("Accessories", "Regular"))
        near("Q2: Bikes share (%)", sum(float(row["udzial_procentowy"]) for row in q2 if row["kategoria"] == "Bikes"), 86, 1)
        near("Q2: Bikes / Expensive share (%)", bikes["udzial_procentowy"] if bikes else None, 81.14, 0.02)
        near("Q2: Bikes / Expensive margin (%)", float(bikes["szacowany_zysk_brutto"]) * 100 / float(bikes["przychod"]) if bikes else None, 9, 2)
        near("Q2: Accessories / Regular margin (%)", float(accessories["szacowany_zysk_brutto"]) * 100 / float(accessories["przychod"]) if accessories else None, 50, 5)

        truth("Q3: all top 10 customers are stores", len(q3) == 10 and all(row["typ_klienta"] == "Store" for row in q3))
        type_revenue = client.query(
            f"SELECT c.customer_type, sum(s.line_total) FROM {DATABASE}.Sales s "
            f"INNER JOIN {DATABASE}.Customer c ON s.customer_key = c.customer_key GROUP BY c.customer_type"
        ).result_rows
        revenue = {kind: float(amount) for kind, amount in type_revenue}
        store_share = revenue.get("Store", 0) * 100 / sum(revenue.values()) if revenue else None
        near("Q3: stores' share (%)", store_share, 73, 2)
        near("Q3: median orders for top 10", median(int(row["liczba_zamowien"]) for row in q3) if q3 else None, 12, 1)

        total_q4 = sum(float(row["przychod"]) for row in q4)
        north_america = sum(float(row["przychod"]) for row in q4 if row["grupa_terytorialna"] == "North America")
        southwest = next((row for row in q4 if row["region"] == "Southwest"), None)
        near("Q4: North America share (%)", north_america * 100 / total_q4 if total_q4 else None, 72, 2)
        near("Q4: Southwest revenue", southwest["przychod"] if southwest else None, 24_000_000, 1_500_000)

        top_bike = next((row for row in q5 if row["kategoria"] == "Bikes" and int(row["pozycja_w_rankingu"]) == 1), None)
        near("Q5: top Bikes revenue", top_bike["przychod"] if top_bike else None, 4_400_000, 500_000)
        truth("Q5: HL Mountain Frame in Components top 3", any(row["kategoria"] == "Components" and row["model"] == "HL Mountain Frame" for row in q5))

        linda = next((row for row in q6 if row["handlowiec"] in ("Linda Mitchell", "Mitchell, Linda")), None)
        truth("Q6: Linda Mitchell leads", bool(linda and int(linda["pozycja_handlowca"]) == 1))
        near("Q6: Linda Mitchell revenue", linda["wygenerowany_przychod"] if linda else None, 10_400_000, 300_000)
        truth("Q6: Linda Mitchell has over 400 orders", bool(linda and int(linda["obsluzone_zamowienia"]) > 400))

        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        page = ["<!doctype html><html lang='pl'><meta charset='utf-8'><title>Q1-Q6</title>",
                "<style>body{font:15px system-ui;margin:2rem}table{border-collapse:collapse;margin:1rem 0 2rem}th,td{border:1px solid #bbb;padding:.4rem;text-align:left}th{background:#eee}.fail{color:#b00}</style><body>",
                "<h1>Wyniki Q1–Q6 z ClickHouse</h1><h2>Kontrola liczb ze scenariusza</h2><table><tr><th>Status</th><th>Kontrola</th><th>Wynik</th><th>Oczekiwano</th></tr>"]
        for label, actual, expected, passed in checks:
            status, css = ("PASS", "") if passed else ("FAIL", "fail")
            page.append(f"<tr><td class='{css}'>{status}</td><td>{html.escape(label)}</td><td>{html.escape(str(actual))}</td><td>{html.escape(expected)}</td></tr>")
        for name, result in results.items():
            page.append(f"<h2>{name}</h2><table><tr>{''.join(f'<th>{html.escape(column)}</th>' for column in result.column_names)}</tr>")
            for row in result.result_rows:
                page.append(f"<tr>{''.join(f'<td>{html.escape(str(value))}</td>' for value in row)}</tr>")
            page.append("</table>")
        OUTPUT_FILE.write_text("\n".join(page + ["</body></html>"]), encoding="utf-8")

        for label, actual, expected, passed in checks:
            print(f"{'PASS' if passed else 'FAIL'}: {label}: {actual} (expected {expected})")
        print(f"\nWyniki zapisano w {OUTPUT_FILE}")
        return 0 if all(check[3] for check in checks) else 1
    except (ClickHouseError, OSError, ValueError, RuntimeError, IndexError, KeyError) as error:
        print(f"Sprawdzenie Q1-Q6 nie powiodło się: {error}", file=sys.stderr)
        return 1
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())