"""One-time (re-runnable) seed script: builds backend/app/data/pricing.db
(SQLite) from the CMS Physician Fee Schedule API, with the local
reference_prices.json list used as illustrative fallback data for any code
the live CMS call can't resolve (rate limit, schema drift, code not in PFS
e.g. supply-level HCPCS codes).

Run with:  python -m app.data.seed_pricing_db
Re-run any time to refresh cached CMS prices.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.services import cms_pfs_client

DATA_DIR = Path(__file__).resolve().parent
SEED_LIST_PATH = DATA_DIR / "reference_prices.json"
DB_PATH = DATA_DIR / "pricing.db"

# How far above/below the CMS national payment amount we treat as a
# "reasonable" fair-price band, to account for regional/payer variance
# around Medicare's single national rate.
VARIANCE_LOW = 0.6
VARIANCE_HIGH = 1.4


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS reference_prices (
            cpt_code TEXT PRIMARY KEY,
            description TEXT NOT NULL,
            keywords TEXT NOT NULL,
            low_price REAL NOT NULL,
            high_price REAL NOT NULL,
            source TEXT NOT NULL,
            last_synced TEXT NOT NULL
        )
        """
    )
    conn.commit()


def upsert_price(
    conn: sqlite3.Connection,
    cpt_code: str,
    description: str,
    keywords: list[str],
    low_price: float,
    high_price: float,
    source: str,
) -> None:
    conn.execute(
        """
        INSERT INTO reference_prices (cpt_code, description, keywords, low_price, high_price, source, last_synced)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(cpt_code) DO UPDATE SET
            description=excluded.description,
            keywords=excluded.keywords,
            low_price=excluded.low_price,
            high_price=excluded.high_price,
            source=excluded.source,
            last_synced=excluded.last_synced
        """,
        (
            cpt_code,
            description,
            json.dumps(keywords),
            low_price,
            high_price,
            source,
            datetime.now(timezone.utc).isoformat(),
        ),
    )


def seed() -> None:
    with open(SEED_LIST_PATH, "r") as f:
        seed_entries = json.load(f)

    conn = sqlite3.connect(DB_PATH)
    init_db(conn)

    cms_hits, fallback_hits = 0, 0
    for entry in seed_entries:
        cpt_code = entry["cpt_code"]
        cms_result = cms_pfs_client.fetch_national_payment_amount(cpt_code)

        if cms_result and cms_result["national_payment_amount"] > 0:
            amount = cms_result["national_payment_amount"]
            upsert_price(
                conn,
                cpt_code=cpt_code,
                description=cms_result["description"] or entry["service_name"],
                keywords=entry["keywords"],
                low_price=round(amount * VARIANCE_LOW, 2),
                high_price=round(amount * VARIANCE_HIGH, 2),
                source="cms_pfs",
            )
            cms_hits += 1
        else:
            # Live CMS lookup failed/unavailable for this code (common for
            # supply-level HCPCS codes CMS doesn't price under PFS, or a
            # transient API issue) — fall back to the illustrative band.
            upsert_price(
                conn,
                cpt_code=cpt_code,
                description=entry["service_name"],
                keywords=entry["keywords"],
                low_price=entry["low"],
                high_price=entry["high"],
                source="illustrative_fallback",
            )
            fallback_hits += 1

    conn.commit()
    conn.close()
    print(
        f"Seeded {len(seed_entries)} codes into {DB_PATH} "
        f"({cms_hits} from live CMS PFS, {fallback_hits} illustrative fallback)."
    )


if __name__ == "__main__":
    seed()
