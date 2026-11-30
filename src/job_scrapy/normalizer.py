import math
import re
from datetime import datetime


def normalize_title(title: str) -> str:
    """Normalize a job title for deduplication and comparison."""
    if not title:
        return ""
    # Lowercase and strip extra whitespace
    title = title.lower().strip()
    # Remove common fluff
    title = re.sub(r'[\(\[\{].*?[\)\]\}]', '', title) # Remove text in brackets
    title = re.sub(r'[^a-z0-9\s]', '', title) # Remove special characters
    return " ".join(title.split())

def normalize_company(company: str) -> str:
    """Normalize a company name."""
    if not company:
        return ""
    company = company.lower().strip()
    # Remove legal suffixes
    company = re.sub(r'\b(inc|llc|ltd|limited|corp|corporation)\b\.?', '', company)
    return " ".join(company.split())

def is_remote_location(location: str) -> bool:
    """Determine if a location string implies remote work."""
    if not location:
        return False
    loc = location.lower()
    return any(keyword in loc for keyword in ['remote', 'wfh', 'work from home', 'anywhere'])

def normalize_timestamp(timestamp_str: str) -> datetime | None:
    """Attempt to parse various timestamp formats into a datetime object."""
    if not timestamp_str:
        return None
        
    # Example formats to try (can be expanded based on sources)
    formats = [
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(timestamp_str, fmt)
        except ValueError:
            continue
            
    return None


def html_to_text(html: str | None) -> str:
    """Strip HTML tags and collapse whitespace."""
    if not html:
        return ""
    from bs4 import BeautifulSoup

    text = BeautifulSoup(html, "html.parser").get_text(" ")
    return " ".join(text.split())


def make_snippet(description: str | None, max_chars: int = 240) -> str:
    """Return a short plain-text preview of a (possibly HTML) job description."""
    text = html_to_text(description)
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rsplit(" ", 1)[0] + "…"


def parse_posted_at(value: object) -> datetime | None:
    """Parse a posting date from unix seconds, ISO strings, dates or datetimes into UTC."""
    from datetime import date, timezone

    if value is None or value == "" or (isinstance(value, float) and math.isnan(value)):
        return None
    try:
        if isinstance(value, datetime):
            dt = value
        elif isinstance(value, date):
            dt = datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
        elif isinstance(value, int | float) or (isinstance(value, str) and value.isdigit()):
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        else:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError, OverflowError, OSError):
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def to_float(value: object) -> float | None:
    """Convert a salary-like value to float, ignoring blanks and NaN."""
    try:
        f = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) or f <= 0 else f
