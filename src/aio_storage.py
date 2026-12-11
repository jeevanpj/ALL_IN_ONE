"""Local-first SQLite persistence for ALL IN ONE.

The database stores append-only snapshots and collection-run metadata.
No provider data is fabricated. The default database lives under data/.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "aio_platform.db"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def database_path() -> Path:
    configured = os.getenv("AIO_DATABASE_PATH", "").strip()
    return Path(configured).expanduser() if configured else DEFAULT_DB_PATH


def get_connection() -> sqlite3.Connection:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path), timeout=20)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA busy_timeout = 20000")
    return connection


def initialize_database() -> None:
    """Create the local schema if it does not already exist."""
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS ingestion_runs (
                run_id INTEGER PRIMARY KEY AUTOINCREMENT,
                dataset_id TEXT NOT NULL,
                source_name TEXT NOT NULL,
                started_at_utc TEXT NOT NULL,
                finished_at_utc TEXT NOT NULL,
                run_status TEXT NOT NULL CHECK (
                    run_status IN ('SUCCESS', 'EMPTY', 'FAILED')
                ),
                records_received INTEGER NOT NULL DEFAULT 0,
                records_saved INTEGER NOT NULL DEFAULT 0,
                error_message TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_runs_started
                ON ingestion_runs(started_at_utc DESC);

            CREATE TABLE IF NOT EXISTS data_records (
                record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL REFERENCES ingestion_runs(run_id),
                dataset_id TEXT NOT NULL,
                record_key TEXT NOT NULL,
                event_time_utc TEXT,
                collected_at_utc TEXT NOT NULL,
                source_name TEXT NOT NULL,
                source_url TEXT,
                data_kind TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_records_dataset_time
                ON data_records(dataset_id, collected_at_utc DESC);

            CREATE INDEX IF NOT EXISTS idx_records_key
                ON data_records(dataset_id, record_key);
            """
        )


def _json_default(value: Any) -> str:
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if hasattr(value, "item"):
        return value.item()
    return str(value)


def _record_key(record: dict[str, Any], index: int) -> str:
    for key in ("event_id", "id", "url", "title", "city", "home"):
        value = record.get(key)
        if value not in (None, ""):
            if key == "home" and record.get("away"):
                return f"{value}__{record['away']}__{record.get('time', index)}"
            return str(value)
    canonical = json.dumps(record, sort_keys=True, ensure_ascii=False, default=_json_default)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def save_dataset(
    dataset_id: str,
    source_name: str,
    records: Iterable[dict[str, Any]],
    source_url: str = "",
    data_kind: str = "PUBLIC_DATA",
) -> dict[str, Any]:
    """Save one provider response as an append-only snapshot and log its run."""
    initialize_database()
    started = utc_now()
    collected = utc_now()
    prepared = [dict(item) for item in records]
    run_status = "SUCCESS" if prepared else "EMPTY"
    inserted = 0
    error_message = None

    try:
        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO ingestion_runs (
                    dataset_id, source_name, started_at_utc, finished_at_utc,
                    run_status, records_received, records_saved, error_message
                ) VALUES (?, ?, ?, ?, ?, ?, 0, NULL)
                """,
                (dataset_id, source_name, started, collected, run_status, len(prepared)),
            )
            run_id = cursor.lastrowid
            rows = []
            for index, record in enumerate(prepared):
                event_time = (
                    record.get("time_utc") or record.get("time")
                    or record.get("seendate") or record.get("date")
                )
                payload = json.dumps(
                    record, ensure_ascii=False, default=_json_default, allow_nan=False
                )
                rows.append((
                    run_id, dataset_id, _record_key(record, index), event_time,
                    collected, source_name, source_url, data_kind, payload,
                ))
            if rows:
                connection.executemany(
                    """
                    INSERT INTO data_records (
                        run_id, dataset_id, record_key, event_time_utc,
                        collected_at_utc, source_name, source_url, data_kind, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    rows,
                )
                inserted = len(rows)
            connection.execute(
                "UPDATE ingestion_runs SET records_saved=? WHERE run_id=?",
                (inserted, run_id),
            )
        return {
            "run_id": run_id, "dataset_id": dataset_id, "source_name": source_name,
            "run_status": run_status, "records_received": len(prepared),
            "records_saved": inserted, "finished_at_utc": collected,
            "error_message": None,
        }
    except (sqlite3.Error, TypeError, ValueError) as exc:
        error_message = f"{type(exc).__name__}: {exc}"
        try:
            with get_connection() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO ingestion_runs (
                        dataset_id, source_name, started_at_utc, finished_at_utc,
                        run_status, records_received, records_saved, error_message
                    ) VALUES (?, ?, ?, ?, 'FAILED', ?, 0, ?)
                    """,
                    (dataset_id, source_name, started, utc_now(), len(prepared), error_message),
                )
                run_id = cursor.lastrowid
        except sqlite3.Error:
            run_id = None
        return {
            "run_id": run_id, "dataset_id": dataset_id, "source_name": source_name,
            "run_status": "FAILED", "records_received": len(prepared),
            "records_saved": 0, "finished_at_utc": utc_now(),
            "error_message": error_message,
        }


def storage_summary() -> dict[str, int]:
    initialize_database()
    with get_connection() as connection:
        runs = connection.execute("SELECT COUNT(*) FROM ingestion_runs").fetchone()[0]
        records = connection.execute("SELECT COUNT(*) FROM data_records").fetchone()[0]
        datasets = connection.execute(
            "SELECT COUNT(DISTINCT dataset_id) FROM data_records"
        ).fetchone()[0]
    return {"runs": runs, "records": records, "datasets": datasets}


def recent_runs(limit: int = 30) -> list[dict[str, Any]]:
    initialize_database()
    limit = min(max(int(limit), 1), 100)
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT run_id, dataset_id, source_name, started_at_utc,
                   finished_at_utc, run_status, records_received,
                   records_saved, error_message
            FROM ingestion_runs
            ORDER BY run_id DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def saved_dataset_names() -> list[str]:
    initialize_database()
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT DISTINCT dataset_id FROM data_records ORDER BY dataset_id"
        ).fetchall()
    return [row[0] for row in rows]


def read_saved_records(dataset_id: str, limit: int = 100) -> list[dict[str, Any]]:
    initialize_database()
    limit = min(max(int(limit), 1), 1000)
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT record_id, run_id, dataset_id, collected_at_utc,
                   source_name, source_url, data_kind, payload_json
            FROM data_records
            WHERE dataset_id=?
            ORDER BY record_id DESC LIMIT ?
            """,
            (dataset_id, limit),
        ).fetchall()
    output = []
    for row in rows:
        item = dict(row)
        item["payload"] = json.loads(item.pop("payload_json"))
        output.append(item)
    return output


def search_saved_records(
    query: str,
    dataset_id: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Search stored dataset IDs, source names and normalized JSON payloads."""
    term = str(query or "").strip()
    if not term:
        return []
    initialize_database()
    limit = min(max(int(limit), 1), 500)
    pattern = f"%{term}%"
    sql = """
        SELECT record_id, run_id, dataset_id, collected_at_utc,
               source_name, source_url, data_kind, payload_json
        FROM data_records
        WHERE (
            dataset_id LIKE ? COLLATE NOCASE
            OR source_name LIKE ? COLLATE NOCASE
            OR payload_json LIKE ? COLLATE NOCASE
        )
    """
    params: list[Any] = [pattern, pattern, pattern]
    if dataset_id:
        sql += " AND dataset_id = ?"
        params.append(str(dataset_id))
    sql += " ORDER BY record_id DESC LIMIT ?"
    params.append(limit)

    with get_connection() as connection:
        rows = connection.execute(sql, params).fetchall()
    output = []
    for row in rows:
        item = dict(row)
        item["payload"] = json.loads(item.pop("payload_json"))
        output.append(item)
    return output

def data_quality_report(stale_after_hours: int = 24) -> list[dict[str, Any]]:
    """Summarize the latest stored snapshot for each dataset.

    Checks are intentionally generic: run status, snapshot age, duplicate keys,
    empty payloads and missing source URLs. Domain-specific required fields
    should be added only when a dataset schema is formally defined.
    """
    initialize_database()
    with get_connection() as connection:
        latest = connection.execute(
            """
            SELECT r.run_id, r.dataset_id, r.source_name, r.finished_at_utc,
                   r.run_status, r.records_received, r.records_saved,
                   COUNT(d.record_id) AS stored_rows,
                   SUM(CASE WHEN d.source_url IS NULL OR d.source_url = ''
                            THEN 1 ELSE 0 END) AS missing_source_urls,
                   SUM(CASE WHEN d.payload_json IS NULL OR d.payload_json = '{}'
                            THEN 1 ELSE 0 END) AS empty_payloads,
                   COUNT(d.record_id) - COUNT(DISTINCT d.record_key) AS duplicate_keys
            FROM ingestion_runs r
            LEFT JOIN data_records d ON d.run_id = r.run_id
            WHERE r.run_id IN (
                SELECT MAX(run_id) FROM ingestion_runs GROUP BY dataset_id
            )
            GROUP BY r.run_id
            ORDER BY r.dataset_id
            """
        ).fetchall()

    now = datetime.now(timezone.utc)
    report = []
    for row in latest:
        item = dict(row)
        try:
            collected = datetime.fromisoformat(item["finished_at_utc"])
            if collected.tzinfo is None:
                collected = collected.replace(tzinfo=timezone.utc)
            age_hours = max(0.0, (now - collected.astimezone(timezone.utc)).total_seconds() / 3600)
        except (TypeError, ValueError):
            age_hours = None

        issues = []
        if item["run_status"] == "FAILED":
            issues.append("Latest collection failed")
        elif item["run_status"] == "EMPTY":
            issues.append("Latest collection returned no records")
        if item["duplicate_keys"]:
            issues.append(f"{item['duplicate_keys']} duplicate record keys")
        if item["empty_payloads"]:
            issues.append(f"{item['empty_payloads']} empty payloads")
        if item["missing_source_urls"]:
            issues.append(f"{item['missing_source_urls']} records missing source URL")
        if age_hours is not None and age_hours > max(1, stale_after_hours):
            issues.append(f"Snapshot older than {max(1, stale_after_hours)} hours")

        item["age_hours"] = round(age_hours, 2) if age_hours is not None else None
        item["quality_status"] = "CHECK" if issues else "OK"
        item["quality_notes"] = "; ".join(issues) if issues else "No generic checks failed"
        report.append(item)
    return report

