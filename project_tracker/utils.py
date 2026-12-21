"""Small reusable helpers: validation, date handling, logging."""
import logging
from datetime import date
from typing import Optional

from dateutil import parser as date_parser

from .exceptions import ValidationError


def normalize(text: str) -> str:
    """Case-insensitive, whitespace-insensitive key used for lookups."""
    return text.strip().casefold()


def require_text(value: Optional[str], field: str) -> str:
    """Return the stripped string or raise if it is empty."""
    if value is None or not value.strip():
        raise ValidationError(f"{field} cannot be empty.")
    return value.strip()


def parse_due_date(text: Optional[str]) -> Optional[str]:
    """Parse a free-form date ('2026-03-01', 'Mar 1 2026') into ISO format."""
    if text is None:
        return None
    try:
        return date_parser.parse(text).date().isoformat()
    except (ValueError, OverflowError) as exc:
        raise ValidationError(
            f"Could not understand date '{text}'. Try YYYY-MM-DD."
        ) from exc


def format_date(iso: Optional[str]) -> str:
    """Human friendly date for display, '-' when missing."""
    if not iso:
        return "-"
    return date.fromisoformat(iso[:10]).strftime("%d %b %Y")


def setup_logging(verbose: bool = False) -> None:
    """Send debug logs to stderr when --verbose is used."""
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )
