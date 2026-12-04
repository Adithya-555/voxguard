"""Hash-chain fingerprints for tamper-evident audit records."""

import hashlib
import json
from typing import Any

GENESIS_HASH = "0" * 64


def calculate_fingerprint(
    record: dict[str, Any],
    previous_hash: str = GENESIS_HASH,
) -> str:
    """Calculate a SHA-256 fingerprint linked to the previous record."""

    canonical_record = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    payload = previous_hash + canonical_record

    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
