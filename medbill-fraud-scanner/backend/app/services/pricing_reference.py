"""Looks up the REAL expected-price range for a line item — from a local
SQLite database seeded from the CMS Physician Fee Schedule API, never from
the AI. See docs/PRD.md Section 6.4 for the full rationale.

Lookup order:
  1. Exact CPT/HCPCS code match in the local `reference_prices` table.
  2. If a code is given but not cached yet, live fallback to the CMS PFS API
     (cms_pfs_client), caching the result for next time.
  3. If no code is available (common for supplies/facility fees), fuzzy
     keyword match against the `keywords`/`description` columns.
  4. If nothing confidently matches, return None — callers must show
     "no reference available" rather than let the AI fabricate a price.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path

from app.services import cms_pfs_client

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "pricing.db"
FUZZY_MATCH_THRESHOLD = 0.55
VARIANCE_LOW = 0.6
VARIANCE_HIGH = 1.4


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def sync_code_from_cms(cpt_code: str) -> dict | None:
    """Live CMS PFS lookup + cache-write fallback for a code not yet in the
    local database. Returns a PricingRecord-shaped dict, or None."""
    result = cms_pfs_client.fetch_national_payment_amount(cpt_code)
    if not result or result["national_payment_amount"] <= 0:
        return None

    amount = result["national_payment_amount"]
    low_price = round(amount * VARIANCE_LOW, 2)
    high_price = round(amount * VARIANCE_HIGH, 2)

    conn = _get_conn()
    conn.execute(
        """
        INSERT INTO reference_prices (cpt_code, description, keywords, low_price, high_price, source, last_synced)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(cpt_code) DO UPDATE SET
            description=excluded.description, low_price=excluded.low_price,
            high_price=excluded.high_price, source=excluded.source, last_synced=excluded.last_synced
        """,
        (
            cpt_code,
            result["description"],
            json.dumps([result["description"].lower()]),
            low_price,
            high_price,
            "cms_pfs",
            datetime.now(timezone.utc).isoformat(),
        ),
    )
    conn.commit()
    conn.close()
    return {
        "cpt_code": cpt_code,
        "service_name": result["description"],
        "low": low_price,
        "high": high_price,
        "source": "cms_pfs",
    }


def _lookup_by_code(cpt_code: str) -> dict | None:
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM reference_prices WHERE cpt_code = ?", (cpt_code,)
    ).fetchone()
    conn.close()
    if row:
        return {
            "cpt_code": row["cpt_code"],
            "service_name": row["description"],
            "low": row["low_price"],
            "high": row["high_price"],
            "source": row["source"],
        }
    return sync_code_from_cms(cpt_code)


def _lookup_by_keyword(description: str) -> dict | None:
    desc_lower = description.lower()
    conn = _get_conn()
    rows = conn.execute("SELECT * FROM reference_prices").fetchall()
    conn.close()

    best_row, best_score = None, 0.0
    for row in rows:
        keywords = json.loads(row["keywords"])
        for keyword in keywords:
            if keyword in desc_lower:
                return {
                    "cpt_code": row["cpt_code"],
                    "service_name": row["description"],
                    "low": row["low_price"],
                    "high": row["high_price"],
                    "source": row["source"],
                }
            score = _similarity(keyword, desc_lower)
            if score > best_score:
                best_score, best_row = score, row

    if best_row and best_score >= FUZZY_MATCH_THRESHOLD:
        return {
            "cpt_code": best_row["cpt_code"],
            "service_name": best_row["description"],
            "low": best_row["low_price"],
            "high": best_row["high_price"],
            "source": best_row["source"],
        }
    return None


def lookup_reference_price(description: str, cpt_code: str | None = None) -> dict | None:
    if not DB_PATH.exists():
        raise RuntimeError(
            f"Pricing database not found at {DB_PATH}. Run `python -m app.data.seed_pricing_db` first."
        )
    if cpt_code:
        result = _lookup_by_code(cpt_code)
        if result:
            return result
    return _lookup_by_keyword(description)
