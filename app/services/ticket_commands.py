"""Validated ticket command payloads."""

from app.schemas import Change, Input, Name, OptionalText, Text
from typing import Literal


class Issue(Input):
    requester_code: Name | None = None
    title: Name
    description: Text
    impact: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    urgency: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    asset_id: int | None = None


class Priority(Change):
    priority: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    reason: Text


class Start(Change):
    status: Literal["IN_PROGRESS"]


class Transition(Change):
    status: Literal[
        "ASSIGNED",
        "IN_PROGRESS",
        "WAITING_FOR_USER",
        "RESOLVED",
        "REOPENED",
        "CLOSED",
        "CANCELLED",
    ]
    assigned_to: int | None = None
    reason: OptionalText = None
    message: OptionalText = None
    resolution_summary: OptionalText = None
    problem_identified: OptionalText = None
    work_performed: OptionalText = None
    solution_applied: OptionalText = None
    additional_info: OptionalText = None


class Routing(Change):
    assigned_to: int
    reason: OptionalText = None


class Note(Change):
    message: Text


class Resolve(Change):
    resolution_summary: Text
    problem_identified: Text
    work_performed: Text
    solution_applied: Text
    additional_info: OptionalText = None


class ReasonAction(Change):
    reason: Text


class CloseAction(Change):
    reason: OptionalText = None


class EscalateAction(Change):
    request_type: Literal["ESCALATION", "REASSIGNMENT_REQUEST"] = "ESCALATION"
    reason: Text


class AttachmentUpload(Input):
    filename: Name
    content_base64: str
    visibility: Literal["PUBLIC", "INTERNAL"] = "PUBLIC"
