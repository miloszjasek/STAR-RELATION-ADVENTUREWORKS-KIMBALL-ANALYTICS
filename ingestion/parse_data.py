"""Export, clean, and transform AdventureWorks2014 data into ClickHouse star schema CSV files."""

from __future__ import annotations

import csv
import datetime as dt
import getpass
import os
import subprocess
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

NULL_SENTINEL = "__NULL__"
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "data"


def query_mssql(sql: str, password: str, container: str = "mssql") -> list[list[str | None]]:
    """Execute a T-SQL query inside the mssql Docker container via sqlcmd and return parsed rows."""
    full_sql = f"SET NOCOUNT ON;\n{sql}\n"
    cmd = [
        "docker",
        "exec",
        "-i",
        container,
        "/opt/mssql-tools18/bin/sqlcmd",
        "-b",
        "-S",
        "localhost",
        "-U",
        "sa",
        "-P",
        password,
        "-C",
        "-d",
        "AdventureWorks2014",
        "-s",
        "\t",
        "-W",
        "-h",
        "-1",
    ]
    res = subprocess.run(cmd, input=full_sql, text=True, capture_output=True, encoding="utf-8")
    if res.returncode != 0:
        raise RuntimeError(f"sqlcmd failed (exit code {res.returncode}):\n{res.stderr}\n{res.stdout}")

    rows: list[list[str | None]] = []
    for raw_line in res.stdout.splitlines():
        line = raw_line.rstrip("\r")
        if not line:
            continue
        fields = [None if cell == NULL_SENTINEL else cell for cell in line.split("\t")]
        rows.append(fields)
    return rows


def clean_text(val: str | None, default: str) -> str:
    """Strip surrounding whitespace and replace NULL or empty strings with a meaningful default."""
    if val is None:
        return default
    cleaned = val.strip()
    return cleaned if cleaned else default


def write_csv(path: Path, headers: list[str], rows: list[list[object]]) -> None:
    """Write rows to a UTF-8 CSV file, encoding None as \\N for ClickHouse Nullable columns."""
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(["\\N" if val is None else val for val in row])


def build_calendar(start: dt.date, end: dt.date) -> list[list[object]]:
    """Generate a contiguous Calendar dimension table for the specified inclusive date range."""
    rows: list[list[object]] = []
    current = start
    while current <= end:
        iso_weekday = current.isoweekday()  # 1=Monday .. 7=Sunday
        rows.append(
            [
                int(current.strftime("%Y%m%d")),
                current.isoformat(),
                current.year,
                (current.month - 1) // 3 + 1,
                current.month,
                current.strftime("%B"),
                current.strftime("%Y-%m"),
                current.day,
                iso_weekday,
                current.strftime("%A"),
                1 if iso_weekday >= 6 else 0,
            ]
        )
        current += dt.timedelta(days=1)
    return rows


def build_product(password: str) -> tuple[list[list[object]], dict[int, int]]:
    """Build the denormalized Product dimension and return (rows, ProductID -> product_key map)."""
    sql = """
    SELECT
        p.ProductID,
        REPLACE(REPLACE(REPLACE(p.Name, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '),
        REPLACE(REPLACE(REPLACE(p.ProductNumber, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '),
        ISNULL(REPLACE(REPLACE(REPLACE(p.Color, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '), '__NULL__'),
        ISNULL(RTRIM(LTRIM(p.ProductLine)), '__NULL__'),
        ISNULL(RTRIM(LTRIM(p.Class)), '__NULL__'),
        CAST(p.StandardCost AS decimal(18, 4)),
        CAST(p.ListPrice AS decimal(18, 4)),
        ISNULL(REPLACE(REPLACE(REPLACE(pm.Name, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '), '__NULL__'),
        ISNULL(REPLACE(REPLACE(REPLACE(psc.Name, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '), '__NULL__'),
        ISNULL(REPLACE(REPLACE(REPLACE(pc.Name, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '), '__NULL__')
    FROM Production.Product AS p
    LEFT JOIN Production.ProductSubcategory AS psc
        ON p.ProductSubcategoryID = psc.ProductSubcategoryID
    LEFT JOIN Production.ProductCategory AS pc
        ON psc.ProductCategoryID = pc.ProductCategoryID
    LEFT JOIN Production.ProductModel AS pm
        ON p.ProductModelID = pm.ProductModelID
    ORDER BY p.ProductID;
    """
    raw_rows = query_mssql(sql, password)

    line_map = {"R": "Road", "M": "Mountain", "T": "Touring", "S": "Standard"}
    class_map = {"H": "High", "M": "Medium", "L": "Low"}

    rows: list[list[object]] = []
    id_to_key: dict[int, int] = {}

    for idx, r in enumerate(raw_rows, start=1):
        product_id = int(r[0])  # type: ignore[arg-type]
        list_price = Decimal(r[7])  # type: ignore[arg-type]
        if list_price < Decimal("20.00"):
            price_category = "Inexpensive"
        elif list_price <= Decimal("75.00"):
            price_category = "Regular"
        elif list_price <= Decimal("750.00"):
            price_category = "High"
        else:
            price_category = "Expensive"

        product_line = line_map.get(clean_text(r[4], ""), "Other")
        prod_class = class_map.get(clean_text(r[5], ""), "Other")

        id_to_key[product_id] = idx
        rows.append(
            [
                idx,
                product_id,
                clean_text(r[1], "UnnamedProduct"),
                clean_text(r[2], "NoNumber"),
                clean_text(r[3], "NoColor"),
                product_line,
                prod_class,
                r[6],
                r[7],
                price_category,
                clean_text(r[8], "NoModel"),
                clean_text(r[9], "NoSubcategory"),
                clean_text(r[10], "NoCategory"),
            ]
        )
    return rows, id_to_key


def build_customer(password: str) -> tuple[list[list[object]], dict[int, int]]:
    """Build the denormalized Customer dimension and return (rows, CustomerID -> customer_key map)."""
    sql = """
    SELECT
        c.CustomerID,
        CASE WHEN c.StoreID IS NOT NULL THEN 'Store' ELSE 'Individual' END AS customer_type,
        ISNULL(REPLACE(REPLACE(REPLACE(p.FirstName, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '), '__NULL__'),
        ISNULL(REPLACE(REPLACE(REPLACE(p.LastName, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '), '__NULL__'),
        ISNULL(REPLACE(REPLACE(REPLACE(s.Name, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '), '__NULL__')
    FROM Sales.Customer AS c
    LEFT JOIN Person.Person AS p
        ON c.PersonID = p.BusinessEntityID
    LEFT JOIN Sales.Store AS s
        ON c.StoreID = s.BusinessEntityID
    ORDER BY c.CustomerID;
    """
    raw_rows = query_mssql(sql, password)

    rows: list[list[object]] = []
    id_to_key: dict[int, int] = {}

    for idx, r in enumerate(raw_rows, start=1):
        customer_id = int(r[0])  # type: ignore[arg-type]
        customer_type = r[1]
        first_name = clean_text(r[2], "NoContact")
        last_name = clean_text(r[3], "NoContact")
        store_name = clean_text(r[4], "NoStore")

        if customer_type == "Store":
            customer_name = store_name
        else:
            customer_name = f"{last_name}, {first_name}"

        id_to_key[customer_id] = idx
        rows.append(
            [
                idx,
                customer_id,
                customer_type,
                customer_name,
                first_name,
                last_name,
                store_name,
            ]
        )
    return rows, id_to_key


def build_territory(password: str) -> tuple[list[list[object]], dict[int, int]]:
    """Build the Territory dimension and return (rows, TerritoryID -> territory_key map)."""
    sql = """
    SELECT
        TerritoryID,
        REPLACE(REPLACE(REPLACE(Name, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '),
        CountryRegionCode,
        [Group]
    FROM Sales.SalesTerritory
    ORDER BY TerritoryID;
    """
    raw_rows = query_mssql(sql, password)

    rows: list[list[object]] = []
    id_to_key: dict[int, int] = {}

    for idx, r in enumerate(raw_rows, start=1):
        territory_id = int(r[0])  # type: ignore[arg-type]
        id_to_key[territory_id] = idx
        rows.append([idx, territory_id, r[1], r[2], r[3]])
    return rows, id_to_key


def build_salesperson(password: str) -> tuple[list[list[object]], dict[int, int]]:
    """Build the Salesperson dimension (including synthetic key 0 for online orders) and ID map."""
    sql = """
    SELECT
        sp.BusinessEntityID,
        REPLACE(REPLACE(REPLACE(p.FirstName, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '),
        REPLACE(REPLACE(REPLACE(p.LastName, CHAR(9), ' '), CHAR(13), ' '), CHAR(10), ' '),
        ISNULL(st.Name, '__NULL__'),
        ISNULL(CAST(CAST(sp.SalesQuota AS decimal(18, 4)) AS varchar(30)), '__NULL__'),
        CAST(sp.Bonus AS decimal(18, 4)),
        CAST(sp.CommissionPct AS decimal(10, 4))
    FROM Sales.SalesPerson AS sp
    INNER JOIN Person.Person AS p
        ON sp.BusinessEntityID = p.BusinessEntityID
    LEFT JOIN Sales.SalesTerritory AS st
        ON sp.TerritoryID = st.TerritoryID
    ORDER BY sp.BusinessEntityID;
    """
    raw_rows = query_mssql(sql, password)

    rows: list[list[object]] = [
        [0, None, "Online (No Salesperson)", "Online", "NoSalesperson", "Online", None, "0.0000", "0.0000"]
    ]
    id_to_key: dict[int, int] = {}

    for idx, r in enumerate(raw_rows, start=1):
        sp_id = int(r[0])  # type: ignore[arg-type]
        first_name = clean_text(r[1], "NoName")
        last_name = clean_text(r[2], "NoName")
        full_name = f"{last_name}, {first_name}"
        assigned_territory = clean_text(r[3], "Unassigned")

        id_to_key[sp_id] = idx
        rows.append(
            [
                idx,
                sp_id,
                full_name,
                first_name,
                last_name,
                assigned_territory,
                r[4],  # Keep sales_quota NULL as None so averages are not skewed by 0
                r[5],
                r[6],
            ]
        )
    return rows, id_to_key


def build_sales(
    password: str,
    product_map: dict[int, int],
    customer_map: dict[int, int],
    territory_map: dict[int, int],
    salesperson_map: dict[int, int],
) -> list[list[object]]:
    """Build the Sales fact table by mapping source business keys to dimension surrogate keys."""
    sql = """
    SELECT
        CONVERT(char(8), soh.OrderDate, 112) AS date_key,
        sod.ProductID,
        soh.CustomerID,
        soh.TerritoryID,
        ISNULL(CAST(soh.SalesPersonID AS varchar(20)), '__NULL__'),
        sod.SalesOrderID,
        sod.SalesOrderDetailID,
        CAST(soh.OnlineOrderFlag AS int),
        sod.OrderQty,
        CAST(sod.UnitPrice AS decimal(18, 4)),
        CAST(sod.UnitPriceDiscount AS decimal(18, 4)),
        CAST(sod.LineTotal AS decimal(18, 6))
    FROM Sales.SalesOrderDetail AS sod
    INNER JOIN Sales.SalesOrderHeader AS soh
        ON sod.SalesOrderID = soh.SalesOrderID
    ORDER BY sod.SalesOrderID, sod.SalesOrderDetailID;
    """
    raw_rows = query_mssql(sql, password)

    rows: list[list[object]] = []
    for r in raw_rows:
        date_key = int(r[0])  # type: ignore[arg-type]
        product_key = product_map[int(r[1])]  # type: ignore[arg-type]
        customer_key = customer_map[int(r[2])]  # type: ignore[arg-type]
        territory_key = territory_map[int(r[3])]  # type: ignore[arg-type]
        salesperson_key = 0 if r[4] is None else salesperson_map[int(r[4])]

        rows.append(
            [
                date_key,
                product_key,
                customer_key,
                territory_key,
                salesperson_key,
                int(r[5]),  # type: ignore[arg-type]
                int(r[6]),  # type: ignore[arg-type]
                int(r[7]),  # type: ignore[arg-type]
                int(r[8]),  # type: ignore[arg-type]
                r[9],
                r[10],
                r[11],
            ]
        )
    return rows


def main() -> None:
    """Run full ETL export from AdventureWorks2014 to CSV and verify reference totals."""
    load_dotenv(BASE_DIR.parent / ".env")
    password = os.environ.get("MSSQL_SA_PASSWORD") or getpass.getpass("Hasło SA dla kontenera mssql: ")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("1/6 Generating Calendar dimension (2011-01-01 .. 2014-12-31)...")
    calendar_rows = build_calendar(dt.date(2011, 1, 1), dt.date(2014, 12, 31))
    write_csv(
        OUTPUT_DIR / "Calendar.csv",
        [
            "date_key",
            "full_date",
            "year",
            "quarter",
            "month",
            "month_name",
            "year_month",
            "day_of_month",
            "day_of_week",
            "day_name",
            "is_weekend",
        ],
        calendar_rows,
    )

    print("2/6 Exporting and cleaning Product dimension...")
    product_rows, product_map = build_product(password)
    write_csv(
        OUTPUT_DIR / "Product.csv",
        [
            "product_key",
            "product_id",
            "product_name",
            "product_number",
            "color",
            "product_line",
            "class",
            "standard_cost",
            "list_price",
            "price_category",
            "model_name",
            "subcategory_name",
            "category_name",
        ],
        product_rows,
    )

    print("3/6 Exporting and cleaning Customer dimension...")
    customer_rows, customer_map = build_customer(password)
    write_csv(
        OUTPUT_DIR / "Customer.csv",
        [
            "customer_key",
            "customer_id",
            "customer_type",
            "customer_name",
            "first_name",
            "last_name",
            "store_name",
        ],
        customer_rows,
    )

    print("4/6 Exporting Territory dimension...")
    territory_rows, territory_map = build_territory(password)
    write_csv(
        OUTPUT_DIR / "Territory.csv",
        ["territory_key", "territory_id", "territory_name", "country_region_code", "territory_group"],
        territory_rows,
    )

    print("5/6 Exporting and cleaning Salesperson dimension...")
    salesperson_rows, salesperson_map = build_salesperson(password)
    write_csv(
        OUTPUT_DIR / "Salesperson.csv",
        [
            "salesperson_key",
            "salesperson_id",
            "full_name",
            "first_name",
            "last_name",
            "assigned_territory",
            "sales_quota",
            "bonus",
            "commission_pct",
        ],
        salesperson_rows,
    )

    print("6/6 Exporting and mapping Sales fact table...")
    sales_rows = build_sales(password, product_map, customer_map, territory_map, salesperson_map)
    write_csv(
        OUTPUT_DIR / "Sales.csv",
        [
            "date_key",
            "product_key",
            "customer_key",
            "territory_key",
            "salesperson_key",
            "sales_order_id",
            "sales_order_detail_id",
            "online_order_flag",
            "order_qty",
            "unit_price",
            "unit_price_discount",
            "line_total",
        ],
        sales_rows,
    )

    total_qty = sum(int(r[8]) for r in sales_rows)  # type: ignore[arg-type]
    total_line_total = sum(Decimal(str(r[11])) for r in sales_rows)
    distinct_orders = len({int(r[5]) for r in sales_rows})  # type: ignore[arg-type]

    print("\n--- Export Summary ---")
    print(f"Calendar:       {len(calendar_rows)} rows")
    print(f"Product:        {len(product_rows)} rows")
    print(f"Customer:       {len(customer_rows)} rows")
    print(f"Territory:      {len(territory_rows)} rows")
    print(f"Salesperson:    {len(salesperson_rows)} rows")
    print(f"Sales:          {len(sales_rows)} rows ({distinct_orders} orders)")
    print(f"Total OrderQty: {total_qty}")
    print(f"Sum LineTotal:  {total_line_total}")

    assert len(sales_rows) == 121317, f"Unexpected Sales row count: {len(sales_rows)}"
    assert distinct_orders == 31465, f"Unexpected distinct order count: {distinct_orders}"
    assert total_qty == 274914, f"Unexpected OrderQty sum: {total_qty}"
    assert total_line_total == Decimal("109846381.399888"), f"LineTotal mismatch: {total_line_total}"
    print("Validation against AdventureWorks2014 reference totals: OK!")


if __name__ == "__main__":
    main()
