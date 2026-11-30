"""UK visa sponsor lookup backed by the Home Office Register of Licensed Sponsors.

The register is a public CSV published (and refreshed most working days) on GOV.UK:
https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers

The CSV's URL changes with every update, so it is resolved through the GOV.UK Content API,
downloaded once, and cached on disk for a day.
"""

import csv
import io
import logging
import re
import threading
import time
from pathlib import Path

import requests

from .config import settings

logger = logging.getLogger(__name__)

CONTENT_API_URL = (
    "https://www.gov.uk/api/content/government/publications/register-of-licensed-sponsors-workers"
)
CACHE_MAX_AGE_SECONDS = 24 * 60 * 60

# Words that do not identify a company and differ between job boards and the register.
_SUFFIXES = {
    "ltd", "limited", "plc", "llp", "llc", "lp", "inc", "incorporated", "corp", "corporation",
    "co", "company", "uk", "gb", "the", "and",
}


def normalize_sponsor_name(name: str) -> str:
    """Reduce a company name to a comparable key ("The Foo & Bar Co. Ltd (UK)" -> "foo bar")."""
    if not name:
        return ""
    name = name.lower().replace("&", " and ")
    name = re.sub(r"[^a-z0-9\s]", " ", name)
    words = [w for w in name.split() if w not in _SUFFIXES]
    return " ".join(words)


class UKSponsorRegister:
    """Lazy, cached index of UK licensed visa sponsors keyed by normalized company name."""

    def __init__(self, cache_path: Path | None = None) -> None:
        self.cache_path = cache_path or Path(settings.cache_dir).expanduser() / "uk_sponsors.csv"
        self._index: dict[str, set[str]] | None = None
        self._lock = threading.Lock()

    # ---- loading -------------------------------------------------------------------------

    def _download(self) -> str:
        meta = requests.get(CONTENT_API_URL, timeout=settings.timeout)
        meta.raise_for_status()
        attachments = meta.json().get("details", {}).get("attachments", [])
        csv_urls = [a["url"] for a in attachments if str(a.get("url", "")).endswith(".csv")]
        if not csv_urls:
            raise RuntimeError("No CSV attachment found on the GOV.UK sponsor register page.")
        res = requests.get(csv_urls[0], timeout=max(settings.timeout, 60))
        res.raise_for_status()
        return res.content.decode("utf-8-sig", errors="replace")

    def _read_csv_text(self) -> str:
        fresh = (
            self.cache_path.exists()
            and time.time() - self.cache_path.stat().st_mtime < CACHE_MAX_AGE_SECONDS
        )
        if fresh:
            return self.cache_path.read_text(encoding="utf-8")
        try:
            text = self._download()
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(text, encoding="utf-8")
            return text
        except Exception as e:
            if self.cache_path.exists():
                logger.warning(f"Sponsor register refresh failed ({e}); using stale cache.")
                return self.cache_path.read_text(encoding="utf-8")
            raise

    @staticmethod
    def build_index(csv_text: str) -> dict[str, set[str]]:
        index: dict[str, set[str]] = {}
        for row in csv.DictReader(io.StringIO(csv_text)):
            key = normalize_sponsor_name(row.get("Organisation Name", ""))
            if key:
                index.setdefault(key, set()).add((row.get("Route") or "").strip())
        return index

    def _ensure_loaded(self) -> dict[str, set[str]]:
        with self._lock:
            if self._index is None:
                self._index = self.build_index(self._read_csv_text())
                logger.info(f"Loaded {len(self._index)} UK licensed sponsors.")
            return self._index

    # ---- lookup --------------------------------------------------------------------------

    def lookup(self, company: str) -> list[str] | None:
        """Return the sponsor routes for a company, or None if it is not on the register.

        Matching is exact on the normalized name, which avoids false positives at the cost of
        missing companies that hire under a different legal name than the one on the job board.
        """
        key = normalize_sponsor_name(company)
        if not key:
            return None
        routes = self._ensure_loaded().get(key)
        return sorted(r for r in routes if r) if routes is not None else None


uk_sponsor_register = UKSponsorRegister()
