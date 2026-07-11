from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class FlagType(str, Enum):
    PRICE_OUTLIER = "price_outlier"
    DUPLICATE = "duplicate"
    UNBUNDLING = "unbundling"
    UPCODING = "upcoding"
    QUANTITY_MISMATCH = "quantity_mismatch"
    PHANTOM_CHARGE = "phantom_charge"


class Confidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Flag(BaseModel):
    type: FlagType
    confidence: Confidence
    reason: str


class LineItem(BaseModel):
    id: str
    raw_text: str
    description: str
    billing_code: Optional[str] = None
    quantity: float = 1
    unit_price: float = 0
    total_price: float = 0


class AnalyzedLineItem(LineItem):
    plain_english_explanation: str = ""
    # expected_price_low/high always come from the real pricing database
    # (CMS PFS-backed), never from the AI. 0/0 means "no reference available".
    expected_price_low: float = 0
    expected_price_high: float = 0
    pricing_source: Optional[str] = None  # e.g. "cms_pfs" | "illustrative_fallback" | None
    variance_pct: float = 0
    flags: list[Flag] = Field(default_factory=list)


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    raw_text_preview: str
    page_count: int


class AnalysisResult(BaseModel):
    document_id: str
    provider_name: Optional[str] = None
    date_of_service: Optional[str] = None
    line_items: list[AnalyzedLineItem]
    total_billed: float
    total_expected: float
    estimated_overbilling: float
    summary_narrative: str
    report_url: Optional[str] = None
