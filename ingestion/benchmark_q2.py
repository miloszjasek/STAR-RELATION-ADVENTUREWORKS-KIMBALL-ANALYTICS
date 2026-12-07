"""Benchmark Q2 server time and read volume on ClickHouse and MSSQL."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from statistics import median

import pandas as pd
from clickhouse_connect.driver.exceptions import ClickHouseError
from dotenv import load_dotenv

from check_queries import get_queries
from compare_sources import MSSQL_QUERIES
from load_clickhouse import get_client

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "data" / "q2_benchmark"
RUNS = 3


def run_mssql_q2(password: str, run: int) -> dict[str, int | float]:
    query = (
        "SET STATISTICS IO, TIME ON;\n"
        f"{MSSQL_QUERIES['Q2']}\nORDER BY 1, 4 DESC;\n"
        "SET STATISTICS IO, TIME OFF;"
    )
    command = [
        "docker", "exec", "-i", "mssql",
        "/opt/mssql-tools18/bin/sqlcmd",
        "-b", "-S", "localhost", "-U", "sa", "-P", password, "-C",
        "-d", "AdventureWorks2014", "-s", "\t", "-W", "-h", "-1",
    ]
    result = subprocess.run(
        command,
        input=query,
        text=True,
        capture_output=True,
        encoding="utf-8",
        timeout=120,
    )
    output = f"{result.stdout}\n{result.stderr}"
    if result.returncode:
        raise RuntimeError(f"MSSQL Q2 run {run} failed: {output.strip()}")

    logical_reads = [int(value) for value in re.findall(r"logical reads\s+(\d+)", output, re.I)]
    elapsed = re.findall(
        r"SQL Server Execution Times:\s*CPU time\s*=\s*\d+ ms,\s*elapsed time\s*=\s*(\d+) ms",
        output,
        re.I,
    )
    if not logical_reads or not elapsed:
        raise RuntimeError(f"Could not parse STATISTICS IO/TIME output for MSSQL run {run}.")

    reads = sum(logical_reads)
    return {
        "run": run,
        "server_time_ms": int(elapsed[-1]),
        "logical_reads": reads,
        "read_mb": reads * 8 / 1024,
    }


def run_clickhouse_q2(client: object, query: str, run: int) -> dict[str, int | float]:
    marker = f"lab6_q2_benchmark_{run}"
    client.query(query, settings={"log_comment": marker})
    client.command("SYSTEM FLUSH LOGS")
    rows = client.query(
        "SELECT query_duration_ms, read_rows, read_bytes "
        "FROM system.query_log "
        "WHERE type = 'QueryFinish' AND log_comment = {marker:String} "
        "ORDER BY event_time DESC LIMIT 1",
        parameters={"marker": marker},
    ).result_rows
    if not rows:
        raise RuntimeError(f"ClickHouse query log has no entry for run {run}.")
    duration_ms, read_rows, read_bytes = rows[0]
    return {
        "run": run,
        "server_time_ms": int(duration_ms),
        "read_rows": int(read_rows),
        "read_bytes": int(read_bytes),
        "read_mb": int(read_bytes) / (1024 * 1024),
    }


def main() -> int:
    load_dotenv(BASE_DIR.parent / ".env", override=True)
    password = os.environ.get("MSSQL_SA_PASSWORD", "")
    if not password:
        print("MSSQL_SA_PASSWORD is missing from .env.", file=sys.stderr)
        return 1

    client = None
    try:
        q2 = get_queries()[1]
        if not q2:
            raise ValueError("Q2 was not found in analytical_queries.sql.")

        records: list[dict[str, int | float | str]] = []
        client = get_client()
        for run in range(1, RUNS + 1):
            records.append({"source": "ClickHouse", **run_clickhouse_q2(client, q2, run)})
            records.append({"source": "SQL Server", **run_mssql_q2(password, run)})

        detail = pd.DataFrame(records)
        summary = pd.DataFrame(
            [
                {
                    "source": source,
                    "median_server_time_ms": median(group["server_time_ms"]),
                    "median_read_mb": median(group["read_mb"]),
                    "logical_reads_per_run": (
                        int(median(group["logical_reads"])) if source == "SQL Server" else None
                    ),
                    "read_bytes_per_run": (
                        int(median(group["read_bytes"])) if source == "ClickHouse" else None
                    ),
                }
                for source, group in detail.groupby("source")
            ]
        )

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        detail.to_csv(OUTPUT_DIR / "runs.csv", index=False)
        summary.to_csv(OUTPUT_DIR / "summary.csv", index=False)
        print("Pomiary pojedynczych uruchomień:")
        print(detail.to_string(index=False))
        print("\nWartości do tabeli (mediana czasu i odczytów):")
        print(summary.to_string(index=False))
        print(f"\nCSV zapisano w: {OUTPUT_DIR}")
        return 0
    except (ClickHouseError, OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print(f"Pomiar Q2 nie powiódł się: {error}", file=sys.stderr)
        return 1
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())