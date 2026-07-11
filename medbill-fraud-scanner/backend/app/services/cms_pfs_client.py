"""Thin client for the free, public CMS Physician Fee Schedule (PFS) API.

Docs: https://pfs.data.cms.gov/about/api

This is the authoritative, no-API-key-required source this project uses for
"what should this procedure actually cost" (see docs/PRD.md Section 6.4) —
Medicare's own published national payment amount per CPT/HCPCS code.

NOTE FOR THE TEAM: pfs.data.cms.gov publishes a new dataset per calendar year
(e.g. "Indicators for 2026") and the exact query parameter names can shift
release to release. If this client starts returning empty results, check
https://pfs.data.cms.gov/about/api and https://pfs.data.cms.gov/dataset/<id>
for the current dataset id and field names, and update DATASET_ID /
the `conditions` params below. The rest of the app degrades gracefully
(falls back to the illustrative seed prices) if this client can't resolve
a code, so this is not a blocking dependency for the demo.
"""
from __future__ import annotations

import requests

BASE_URL = "https://pfs.data.cms.gov/api/1"
# "Indicators for 2026" dataset — update if CMS publishes a newer one.
DATASET_ID = "7c7df311-5315-4f38-b9ed-fd62f8bebe11"
REQUEST_TIMEOUT_SECONDS = 8


def fetch_national_payment_amount(hcpcs_code: str) -> dict | None:
    """Looks up the Medicare national payment amount + description for a
    single CPT/HCPCS code from the live CMS PFS API.

    Returns None on any failure (not found, network error, schema change) —
    callers must treat that as 'no live reference available' and fall back
    to the local seed data, never as license to let the AI invent a price.
    """
    try:
        response = requests.get(
            f"{BASE_URL}/datastore/query/{DATASET_ID}/0",
            params={
                "conditions[0][property]": "hcpcs_cd",
                "conditions[0][value]": hcpcs_code,
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        if not results:
            return None
        row = results[0]
        amount = row.get("nat_payment_amt") or row.get("payment_amount") or row.get("par_amt")
        if amount is None:
            return None
        return {
            "cpt_code": hcpcs_code,
            "description": row.get("description") or row.get("short_description") or "",
            "national_payment_amount": float(amount),
        }
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return None
