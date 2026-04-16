"""SQLite DB 연결 + 마이그레이션.

데이터 4층 매핑:
- 1층 입력: surveys
- 2층 보강: diagnoses (파생지표 JSON)
- 3층 외부: benchmark_aggregates, gov_programs
- 4층 누적: benchmark_contributions, llm_calls
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from loguru import logger

from ..core.config import get_settings

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS surveys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    user_hash TEXT,
    industry TEXT NOT NULL,
    region TEXT,
    employees INTEGER NOT NULL,
    revenue_band TEXT NOT NULL,
    answers_json TEXT NOT NULL,
    free_text TEXT NOT NULL,
    extras_json TEXT
);

CREATE TABLE IF NOT EXISTS diagnoses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    survey_id INTEGER NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    scores_json TEXT NOT NULL,
    bottleneck_json TEXT NOT NULL,
    bm_card_json TEXT NOT NULL,
    prescriptions_json TEXT NOT NULL,
    critic_flags_json TEXT NOT NULL,
    model_versions_json TEXT NOT NULL,
    degraded INTEGER NOT NULL DEFAULT 0,
    total_cost_krw REAL NOT NULL DEFAULT 0.0
);

CREATE TABLE IF NOT EXISTS llm_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    diagnosis_id INTEGER REFERENCES diagnoses(id) ON DELETE SET NULL,
    ts TEXT NOT NULL DEFAULT (datetime('now')),
    agent TEXT NOT NULL,
    model TEXT NOT NULL,
    tokens_in INTEGER,
    tokens_out INTEGER,
    cost_krw REAL,
    latency_ms INTEGER,
    status TEXT
);

CREATE TABLE IF NOT EXISTS benchmark_aggregates (
    industry TEXT NOT NULL,
    area_key TEXT NOT NULL,
    n INTEGER NOT NULL,
    mean REAL NOT NULL,
    p25 REAL NOT NULL,
    p50 REAL NOT NULL,
    p75 REAL NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY(industry, area_key)
);

CREATE TABLE IF NOT EXISTS benchmark_contributions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    industry TEXT NOT NULL,
    area_key TEXT NOT NULL,
    score REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS gov_programs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT,
    title TEXT NOT NULL,
    eligibility_json TEXT,
    deadline TEXT,
    url TEXT,
    fetched_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS paid_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    diagnosis_id INTEGER NOT NULL REFERENCES diagnoses(id),
    tier TEXT NOT NULL,
    toss_payment_key TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    pdf_path TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS audit_errors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL DEFAULT (datetime('now')),
    area TEXT,
    payload TEXT,
    stack TEXT
);

CREATE INDEX IF NOT EXISTS idx_diagnoses_survey ON diagnoses(survey_id);
CREATE INDEX IF NOT EXISTS idx_llm_calls_diag ON llm_calls(diagnosis_id);
CREATE INDEX IF NOT EXISTS idx_bench_contrib ON benchmark_contributions(industry, area_key);
"""


def _db_path() -> Path:
    return get_settings().db_absolute_path


def init_db() -> None:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    logger.info(f"SQLite 초기화 완료: {path}")


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
