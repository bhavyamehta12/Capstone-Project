"""Deterministic text rules and elapsed-time service objectives."""

import re
from datetime import timedelta

from app.config import settings
from app.models import AppSetting
from app.utils.errors import SLAConfigurationError

RULES = {
    "outage": (
        "NETWORK",
        "CRITICAL",
        r"\b(company wide outage|office wide outage|everyone is offline|network down for everyone)\b",
        "A shared network outage affects multiple people.",
    ),
    "power": (
        "HARDWARE",
        "HIGH",
        r"\b(laptop|computer|desktop|pc)\b.{0,45}\b(not starting|won t start|won t turn on|no power|not booting|will not start|not charging)\b",
        "A computer cannot start or charge. Hardware failure blocks work.",
    ),
    "blocked": (
        "ACCESS",
        "HIGH",
        r"\b(locked out|cannot log in|access denied)\b",
        "Sign-in or access is blocked.",
    ),
    "network": (
        "NETWORK",
        "MEDIUM",
        r"\b(network|wifi|wi fi|vpn|internet)\b",
        "The issue mentions connectivity.",
    ),
    "access": (
        "ACCESS",
        "MEDIUM",
        r"\b(password|login|permission|account)\b",
        "The issue concerns account access.",
    ),
    "software": (
        "SOFTWARE",
        "MEDIUM",
        r"\b(software|application|app|install|crash|crashes)\b",
        "The issue mentions an application or installation.",
    ),
    "device": (
        "HARDWARE",
        "MEDIUM",
        r"\b(laptop|desktop|mouse|printer|screen|monitor|keyboard|computer|charger)\b",
        "A physical device is mentioned.",
    ),
    "question": (
        "OTHER",
        "LOW",
        r"\b(how do i|question|request information)\b",
        "This looks like an information request.",
    ),
}


def classify(title: str, description: str) -> dict[str, str]:
    """Prioritize explicit outage and hardware failures before lower-severity terms."""
    content = " ".join(re.findall(r"\w+", f"{title} {description}".lower()))
    content = re.sub(
        r"\b(?:no|not|without) (?:a |an )?(?:network|wifi|software|hardware|login|office wide outage|company wide outage)\b",
        "",
        content,
    )
    hits = [key for key, (_, _, pattern, _) in RULES.items() if re.search(pattern, content)]
    ordered = list(filter(lambda key: key in hits, RULES))
    rule = ordered[0] if ordered else "fallback"
    category, priority, _, reason = RULES.get(
        rule, ("OTHER", "MEDIUM", "", "No specific match. Standard review required.")
    )
    return dict(category=category, priority=priority, rule=rule, explanation=reason)


def target(priority: str, db=None) -> int:
    key = "SLA_" + priority
    if priority not in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
        raise SLAConfigurationError("Invalid SLA policy")
    if db is not None:
        row = db.get(AppSetting, key)
        if row is not None:
            try:
                val = int(row.value)
            except ValueError as exc:
                raise SLAConfigurationError("Invalid SLA policy") from exc
            if not 1 <= val <= 8760:
                raise SLAConfigurationError("Invalid SLA policy")
            return val
    value = getattr(settings(), key, 0)
    if not 1 <= value <= 8760:
        raise SLAConfigurationError("Invalid SLA policy")
    return value


def sla(item, clock) -> dict:
    """Freeze elapsed time at resolution or cancellation, independently of closure."""
    deadline = item.created_at + timedelta(hours=item.hours)
    end = item.resolved_at or getattr(item, "cancelled_at", None) or clock
    seconds = (deadline - end).total_seconds()
    total_seconds = item.hours * 3600
    is_closed_or_cancelled = getattr(item, "status", None) == "CANCELLED"
    breached = False if is_closed_or_cancelled else seconds < 0
    warning = (
        not is_closed_or_cancelled
        and not item.resolved_at
        and not breached
        and seconds <= min(1800, total_seconds * 0.25)
    )
    if is_closed_or_cancelled:
        sla_status = "CANCELLED"
    elif breached:
        sla_status = "BREACHED"
    elif item.resolved_at:
        sla_status = "MET"
    elif warning:
        sla_status = "WARNING"
    else:
        sla_status = "WITHIN_TARGET"
    duration = (
        (item.resolved_at - item.created_at).total_seconds() if item.resolved_at else None
    )
    return dict(
        deadline=deadline,
        remaining_seconds=seconds,
        breached=breached,
        warning=warning,
        sla_status=sla_status,
        duration_seconds=duration,
        server_time=clock,
    )
