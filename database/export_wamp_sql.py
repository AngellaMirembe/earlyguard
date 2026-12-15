"""Generate a complete, phpMyAdmin / WAMP MySQL 8.x ready SQL dump (`wamp_earlyguard.sql`)
containing:
  1. CREATE DATABASE IF NOT EXISTS `earlyguard`
  2. All 31 normalized InnoDB UTF8MB4 tables with primary keys, foreign keys & indexes
  3. All seeded realistic records (7 roles, permissions, 3 Rwenzori districts, 7 user accounts
     with real Argon2id password hashes, stations, sensors, readings, AI models, predictions,
     hospitals, evacuation centres, road black spots, multilingual templates, alerts & reports).
"""
import datetime
import json
import os
import sys

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, BACKEND_DIR)

from sqlalchemy import create_engine
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateIndex, CreateTable

from app.core.database import Base
import app.models  # noqa: F401
from app.services.seed_service import seed_database


def sql_literal(val) -> str:
    if val is None:
        return "NULL"
    if isinstance(val, bool):
        return "1" if val else "0"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, (dict, list)):
        s = json.dumps(val, ensure_ascii=False)
        return "'" + s.replace("\\", "\\\\").replace("'", "''") + "'"
    if isinstance(val, datetime.datetime):
        return f"'{val.strftime('%Y-%m-%d %H:%M:%S')}'"
    s = str(val)
    return "'" + s.replace("\\", "\\\\").replace("'", "''") + "'"


def generate_wamp_sql(output_path: str) -> None:
    # Seed into an in-memory SQLite database so every UUID & Argon2id hash is generated cleanly
    mem_engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=mem_engine)
    Session = sessionmaker(bind=mem_engine)
    db = Session()
    seed_database(db)

    mysql_dialect = mysql.dialect()
    lines = [
        "-- ============================================================================",
        "-- EarlyGuard MySQL / WAMP 8.x Complete Schema + Seed Data",
        "-- Generated for phpMyAdmin / WAMP Server (MySQL 8.0 / 8.4 / MariaDB 10.6+)",
        "-- Import directly in phpMyAdmin -> Import -> Choose this file -> Go",
        "-- ============================================================================",
        "",
        "SET NAMES utf8mb4;",
        "SET FOREIGN_KEY_CHECKS = 0;",
        "",
        "CREATE DATABASE IF NOT EXISTS `earlyguard`",
        "  CHARACTER SET utf8mb4",
        "  COLLATE utf8mb4_unicode_ci;",
        "USE `earlyguard`;",
        "",
    ]

    # 1. DDL for all 31 tables in dependency order
    for table in Base.metadata.sorted_tables:
        lines.append(f"DROP TABLE IF EXISTS `{table.name}`;")
        ddl = str(CreateTable(table).compile(dialect=mysql_dialect)).strip()
        lines.append(f"{ddl} ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;")
        for idx in table.indexes:
            idx_ddl = str(CreateIndex(idx).compile(dialect=mysql_dialect)).strip()
            lines.append(f"{idx_ddl};")
        lines.append("")

    # 2. INSERT statements for every seeded row
    with mem_engine.connect() as conn:
        for table in Base.metadata.sorted_tables:
            rows = conn.execute(table.select()).mappings().all()
            if not rows:
                continue
            cols = [c.name for c in table.columns]
            col_sql = ", ".join(f"`{c}`" for c in cols)
            lines.append(f"-- Seed data for `{table.name}` ({len(rows)} rows)")
            for row in rows:
                vals = ", ".join(sql_literal(row[c]) for c in cols)
                lines.append(f"INSERT INTO `{table.name}` ({col_sql}) VALUES ({vals});")
            lines.append("")

    lines.append("SET FOREIGN_KEY_CHECKS = 1;")
    lines.append("")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    db.close()
    print(f"Wrote WAMP SQL dump ({len(lines)} lines) to {output_path}")


if __name__ == "__main__":
    out = os.path.abspath(os.path.join(os.path.dirname(__file__), "wamp_earlyguard.sql"))
    generate_wamp_sql(out)
