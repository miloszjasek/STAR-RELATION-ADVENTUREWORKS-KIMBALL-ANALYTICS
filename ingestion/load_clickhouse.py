"""Load generated AdventureWorks CSV files into ClickHouse Cloud.

Configure CLICKHOUSE_HOST, CLICKHOUSE_USER, and CLICKHOUSE_PASSWORD before running.
CLICKHOUSE_PORT defaults to 8443. Use --replace to clear existing target tables.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

import clickhouse_connect
from clickhouse_connect.driver.exceptions import ClickHouseError
from clickhouse_connect.driver.tools import insert_file
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SCHEMA_FILE = BASE_DIR / "schema_clickhouse.sql"
DATABASE = "adventureworks_olap"
TABLES = (
    "Calendar",
    "Product",
    "Customer",
    "Territory",
    "Salesperson",
    "Sales",
)


def get_client() -> clickhouse_connect.driver.Client:
    """Create a secure ClickHouse client using environment configuration."""
    raw_host = os.environ.get("CLICKHOUSE_HOST", "").strip()
    username = os.environ.get("CLICKHOUSE_USER", "").strip()
    password = os.environ.get("CLICKHOUSE_PASSWORD", "")
    if not raw_host or not username or not password:
        raise ValueError(
            "Set CLICKHOUSE_HOST, CLICKHOUSE_USER, and CLICKHOUSE_PASSWORD."
        )

    endpoint = urlsplit(raw_host if "://" in raw_host else f"https://{raw_host}")
    if endpoint.scheme != "https" or not endpoint.hostname:
        raise ValueError("CLICKHOUSE_HOST must be an HTTPS ClickHouse Cloud endpoint.")

    port = int(os.environ.get("CLICKHOUSE_PORT", endpoint.port or 8443))
    return clickhouse_connect.get_client(
        host=endpoint.hostname,
        port=port,
        username=username,
        password=password,
        secure=True,
        connect_timeout=15,
        send_receive_timeout=300,
    )


def validate_csv_files() -> None:
    missing = [table for table in TABLES if not (DATA_DIR / f"{table}.csv").is_file()]
    if missing:
        names = ", ".join(f"{table}.csv" for table in missing)
        raise FileNotFoundError(f"Missing generated CSV file(s): {names}")


def create_schema(client: clickhouse_connect.driver.Client) -> None:
    schema = SCHEMA_FILE.read_text(encoding="utf-8")
    schema = re.sub(r"(?m)^\s*--[^\n]*(?:\n|$)", "", schema)
    for statement in schema.split(";"):
        if statement.strip():
            client.command(statement)


def load_data(client: clickhouse_connect.driver.Client, replace: bool) -> None:
    row_counts = {
        table: int(
            client.query(
                f"SELECT count() FROM {DATABASE}.{table}"
            ).result_rows[0][0]
        )
        for table in TABLES
    }
    populated = [table for table, count in row_counts.items() if count]
    if populated and not replace:
        names = ", ".join(populated)
        raise RuntimeError(
            f"Target table(s) already contain data: {names}. "
            "Use --replace to truncate and reload them."
        )

    if replace:
        for table in TABLES:
            client.command(f"TRUNCATE TABLE {DATABASE}.{table}")

    for table in TABLES:
        csv_path = DATA_DIR / f"{table}.csv"
        insert_file(
            client,
            table,
            str(csv_path),
            database=DATABASE,
            fmt="CSVWithNames",
        )
        count = client.query(
            f"SELECT count() FROM {DATABASE}.{table}"
        ).result_rows[0][0]
        print(f"{table}: załadowano {count} wierszy")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--replace",
        action="store_true",
        help="truncate the six target tables before loading the CSV files",
    )
    args = parser.parse_args()

    try:
        load_dotenv(BASE_DIR.parent / ".env")
        validate_csv_files()
        client = get_client()
        try:
            client.query("SELECT 1")
            create_schema(client)
            load_data(client, replace=args.replace)
        finally:
            client.close()
    except (ClickHouseError, OSError, ValueError) as exc:
        print(f"Ładowanie do ClickHouse nie powiodło się: {exc}", file=sys.stderr)
        return 1

    print(f"Dane załadowano do bazy {DATABASE} w ClickHouse.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())