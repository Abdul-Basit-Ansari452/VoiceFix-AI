from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    StringConstraints,
)


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Item(Schema, validate_assignment=True):
    product_id: str | None
    quantity: StrictInt | None
    size: str | None
    modifications: list[str]


class Transaction(Schema, validate_assignment=True):
    intent: Literal[
        "track_order",
        "cancel_order",
        "modify_order",
        "create_order",
        "request_refund",
        "unsupported",
    ]
    order_id: str | None = None
    items: list[Item] = Field(default_factory=list)
    excluded_order_ids: list[str] = Field(default_factory=list)


class Candidate(Transaction):
    ambiguities: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)


class Result(Schema):
    status: Literal[
        "ready_for_read",
        "requires_confirmation",
        "clarification_required",
        "handoff",
        "error",
    ] = "error"
    transaction: Candidate | None = None
    transcript: str = ""
    alternative: str | None = None
    ambiguities: list[str] = Field(default_factory=list)
    routing_reason: str = "shared initial pass"
    clarification_question: str | None = None
    latency_ms: float = 0
    calls: list[dict] = Field(default_factory=list)
    cost: float | None = None
    proposal_id: str | None = None
    order_status: str | None = None


class Clarification(Schema):
    run_id: str
    session_id: str
    clarification: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]


class Confirmation(Schema):
    session_id: str
    proposal_id: str
    confirmed: StrictBool


class Label(Schema):
    session_id: str
    run_id: str
    expected: Transaction
