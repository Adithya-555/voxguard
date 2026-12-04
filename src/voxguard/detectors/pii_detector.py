"""Deterministic detection of common personally identifiable information."""

import re

from pydantic import BaseModel, ConfigDict


class PIIFinding(BaseModel):
    """A detected instance of potentially sensitive information."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    pii_type: str
    matched_value: str
    start: int
    end: int


EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+?\d[\d\s().-]{8,}\d)(?!\w)"
)

CARD_PATTERN = re.compile(
    r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)"
)


def _passes_luhn(value: str) -> bool:
    """Validate a numeric string using the Luhn checksum."""

    digits = [int(char) for char in value if char.isdigit()]

    if not 13 <= len(digits) <= 19:
        return False

    checksum = 0

    for index, digit in enumerate(reversed(digits)):
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit

    return checksum % 10 == 0


def detect_pii(text: str) -> list[PIIFinding]:
    """Find email addresses, phone numbers and valid card-like numbers."""

    if not isinstance(text, str):
        raise TypeError("Input must be a string.")

    findings: list[PIIFinding] = []
    occupied_spans: list[tuple[int, int]] = []

    for match in EMAIL_PATTERN.finditer(text):
        findings.append(
            PIIFinding(
                pii_type="email",
                matched_value=match.group(),
                start=match.start(),
                end=match.end(),
            )
        )
        occupied_spans.append((match.start(), match.end()))

    for match in CARD_PATTERN.finditer(text):
        value = match.group()
        digits = "".join(char for char in value if char.isdigit())

        if _passes_luhn(digits):
            findings.append(
                PIIFinding(
                    pii_type="credit_card",
                    matched_value=value,
                    start=match.start(),
                    end=match.end(),
                )
            )
            occupied_spans.append((match.start(), match.end()))

    for match in PHONE_PATTERN.finditer(text):
        if any(
            match.start() < end and match.end() > start
            for start, end in occupied_spans
        ):
            continue

        digits = "".join(char for char in match.group() if char.isdigit())

        if 10 <= len(digits) <= 15:
            findings.append(
                PIIFinding(
                    pii_type="phone",
                    matched_value=match.group(),
                    start=match.start(),
                    end=match.end(),
                )
            )

    return sorted(findings, key=lambda item: item.start)
