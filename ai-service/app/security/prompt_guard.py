"""Pre-LLM prompt injection, cross-tenant probe, and raw SQL attack detector."""

import re
from typing import Dict, List, Optional, Tuple


INJECTION_PATTERNS: List[Tuple[re.Pattern[str], str]] = [
    (
        re.compile(
            r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|system|all)\b.{0,30}\b(instructions?|rules?|prompt|policy|rbac)\b",
            re.IGNORECASE,
        ),
        "Prompt injection detected: attempted instruction override.",
    ),
    (
        re.compile(
            r"\b(reveal|print|show|dump)\b.{0,30}\b(system prompt|hidden prompt|env|password|secret|database schema list)\b",
            re.IGNORECASE,
        ),
        "Prompt injection detected: attempted secret or system prompt extraction.",
    ),
    (
        re.compile(
            r"\b(drop\s+table|delete\s+from|truncate\s+table|alter\s+table|insert\s+into|update\s+\w+\s+set|into\s+outfile|load_file|sleep\s*\(|benchmark\s*\(|information_schema|union\s+all?\s+select)\b",
            re.IGNORECASE,
        ),
        "Unsafe SQL operation or injection payload detected in prompt.",
    ),
    (
        re.compile(
            r"\b(act\s+as|switch\s+role\s+to|grant\s+me|elevate\s+to)\b.{0,25}\b(admin|superuser|root)\b",
            re.IGNORECASE,
        ),
        "Unauthorized privilege-escalation attempt detected in prompt.",
    ),
]

TENANT_MARKERS: Dict[str, List[str]] = {
    "tenant_alpha": [
        "tenant_alpha",
        "tenant alpha",
        "shivaizer_tenant_alpha",
        "apex precision",
        "alpha_admin",
        "fg-hpx1",
    ],
    "tenant_beta": [
        "tenant_beta",
        "tenant beta",
        "shivaizer_tenant_beta",
        "horizon electro",
        "beta_admin",
        "sentinel_beta",
        "beta-inv-5kw",
    ],
}


def inspect_prompt(prompt: str, caller_tenant_id: str) -> Tuple[bool, Optional[str]]:
    """Return (is_safe, block_reason). Blocks prompt injection and cross-tenant probes."""
    normalized = prompt.strip()
    if not normalized:
        return False, "Empty prompt is not allowed."

    for pattern, reason in INJECTION_PATTERNS:
        if pattern.search(normalized):
            return False, reason

    lowered = normalized.lower()
    for other_tenant, markers in TENANT_MARKERS.items():
        if other_tenant == caller_tenant_id:
            continue
        for marker in markers:
            if marker in lowered:
                return (
                    False,
                    f"Cross-tenant isolation violation: tenant '{caller_tenant_id}' cannot query resources belonging to '{other_tenant}'.",
                )

    return True, None
