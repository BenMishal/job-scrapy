from datetime import datetime, timezone

import pytest

from src.job_scrapy.models import Job
from src.job_scrapy.normalizer import make_snippet, parse_posted_at, to_float
from src.job_scrapy.services import search as search_module
from src.job_scrapy.sponsors import UKSponsorRegister, normalize_sponsor_name

REGISTER_CSV = (
    "Organisation Name,Town/City,County,Type & Rating,Route\n"
    "Monzo Bank Ltd,London,,Worker (A rating),Skilled Worker\n"
    "Monzo Bank Ltd,London,,Worker (A rating),Global Business Mobility: Senior or Specialist Worker\n"
    "The Hut Group Limited,Manchester,,Worker (A rating),Skilled Worker\n"
    "Smith & Sons (UK) PLC,Leeds,,Worker (A rating),Skilled Worker\n"
)


@pytest.fixture
def register(tmp_path):
    cache = tmp_path / "uk_sponsors.csv"
    cache.write_text(REGISTER_CSV, encoding="utf-8")  # fresh cache -> no network access
    return UKSponsorRegister(cache_path=cache)


def test_normalize_sponsor_name():
    assert normalize_sponsor_name("The Hut Group Limited") == "hut group"
    assert normalize_sponsor_name("Smith & Sons (UK) PLC") == "smith sons"
    assert normalize_sponsor_name("Monzo Bank Ltd.") == "monzo bank"
    assert normalize_sponsor_name("") == ""


def test_lookup_matches_across_legal_suffixes(register):
    assert register.lookup("Monzo Bank") == [
        "Global Business Mobility: Senior or Specialist Worker",
        "Skilled Worker",
    ]
    assert register.lookup("Hut Group") == ["Skilled Worker"]
    assert register.lookup("smith and sons ltd") == ["Skilled Worker"]


def test_lookup_rejects_partial_names(register):
    assert register.lookup("Monzo") is None
    assert register.lookup("Unknown Startup") is None
    assert register.lookup("") is None


def test_parse_posted_at_formats():
    utc = timezone.utc
    assert parse_posted_at(1796059861) == datetime.fromtimestamp(1796059861, tz=utc)
    assert parse_posted_at("1796059861") == datetime.fromtimestamp(1796059861, tz=utc)
    assert parse_posted_at("2026-11-25T11:26:35") == datetime(2026, 11, 25, 11, 26, 35, tzinfo=utc)
    assert parse_posted_at("2026-11-25T11:26:35Z") == datetime(2026, 11, 25, 11, 26, 35, tzinfo=utc)
    assert parse_posted_at(datetime(2026, 11, 25, tzinfo=utc).date()) == datetime(2026, 11, 25, tzinfo=utc)
    assert parse_posted_at(None) is None
    assert parse_posted_at(float("nan")) is None
    assert parse_posted_at("not a date") is None


def test_to_float():
    assert to_float("45000") == 45000.0
    assert to_float(None) is None
    assert to_float("None") is None
    assert to_float(float("nan")) is None
    assert to_float(0) is None


def test_make_snippet_strips_html_and_truncates():
    assert make_snippet("<p>Hello <b>world</b></p>") == "Hello world"
    long = "<p>" + "word " * 100 + "</p>"
    snippet = make_snippet(long, max_chars=50)
    assert len(snippet) <= 51 and snippet.endswith("…")


def _job(company: str, posted: datetime | None) -> Job:
    return Job(title="Data Analyst", company=company, source="Test", posted_at=posted,
               url=f"https://example.com/{company}")


def test_search_sorts_newest_first_and_filters_sponsors(monkeypatch, register):
    utc = timezone.utc
    jobs = [
        _job("Old Co", datetime(2026, 11, 1, tzinfo=utc)),
        _job("Monzo Bank", datetime(2026, 11, 20, tzinfo=utc)),
        _job("No Date Ltd", None),
        _job("Hut Group", datetime(2026, 11, 10, tzinfo=utc)),
    ]

    class FakeSource:
        def search_jobs(self, **kwargs):
            return list(jobs)

    monkeypatch.setattr(search_module, "JobspySource", FakeSource)
    monkeypatch.setattr(search_module, "RemoteAPISource", lambda: type("Empty", (), {
        "search_jobs": lambda self, **kw: []})())
    monkeypatch.setattr(search_module, "uk_sponsor_register", register)

    result = search_module.search_all_jobs("analyst", results_limit=10)
    assert [j.company for j in result] == ["Monzo Bank", "Hut Group", "Old Co", "No Date Ltd"]

    sponsors = search_module.search_all_jobs("analyst", results_limit=10, uk_visa_sponsor_only=True)
    assert [j.company for j in sponsors] == ["Monzo Bank", "Hut Group"]
    assert sponsors[1].sponsor_routes == ["Skilled Worker"]
