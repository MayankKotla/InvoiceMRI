"""Minimal in-memory session store for uploaded documents and their
analysis results. Deliberately not a real database (see docs/PRD.md Section
10, Non-Functional Requirements: privacy) — nothing here survives a process
restart, and nothing here is patient data at rest beyond the demo session.
"""
from __future__ import annotations

from threading import Lock


class _DocumentStore:
    def __init__(self) -> None:
        self._documents: dict[str, dict] = {}
        self._analyses: dict[str, dict] = {}
        self._lock = Lock()

    def save_document(self, document_id: str, raw_text: str, filename: str) -> None:
        with self._lock:
            self._documents[document_id] = {"raw_text": raw_text, "filename": filename}

    def get_document(self, document_id: str) -> dict | None:
        return self._documents.get(document_id)

    def save_analysis(self, document_id: str, analysis: dict) -> None:
        with self._lock:
            self._analyses[document_id] = analysis

    def get_analysis(self, document_id: str) -> dict | None:
        return self._analyses.get(document_id)


document_store = _DocumentStore()
