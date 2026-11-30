import logging

import requests

from ..config import settings
from ..models import Job
from ..normalizer import is_remote_location, parse_posted_at, to_float
from .base import JobSource

logger = logging.getLogger(__name__)

HIMALAYAS_PAGE_SIZE = 20
HIMALAYAS_MAX_PAGES = 2


class RemoteAPISource(JobSource):
    """Queries open job APIs (Remotive, Arbeitnow, Himalayas). No API keys required."""

    def search_jobs(self, search_terms: list[str], location: str = "Remote", **kwargs) -> list[Job]:
        logger.info(f"Starting Remote APIs search for {search_terms}")

        def is_relevant(title: str) -> bool:
            if not search_terms:
                return True
            title_lower = title.lower()
            return any(term.lower() in title_lower for term in search_terms)

        jobs: list[Job] = []
        jobs += self._remotive(is_relevant)
        jobs += self._arbeitnow(is_relevant)
        for term in search_terms or [""]:
            jobs += self._himalayas(term)
        return jobs

    @staticmethod
    def _remotive(is_relevant) -> list[Job]:
        """Remotive's free API returns a small, 24h-delayed feed and ignores search filters,
        so fetch it once (they ask for at most a few calls a day) and filter by title."""
        jobs: list[Job] = []
        try:
            res = requests.get("https://remotive.com/api/remote-jobs", timeout=settings.timeout)
            if res.ok:
                for j in res.json().get("jobs", []):
                    if is_relevant(j.get("title", "")):
                        jobs.append(Job(
                            title=j.get("title", ""),
                            company=(j.get("company_name") or "").strip(),
                            location=j.get("candidate_required_location") or "Remote",
                            url=j.get("url", ""),
                            source="Remotive",
                            source_id=str(j.get("id", "")) or None,
                            description=j.get("description", ""),
                            posted_at=parse_posted_at(j.get("publication_date")),
                            employment_type=j.get("job_type") or None,
                            job_type=j.get("category") or None,
                            skills=[str(t) for t in j.get("tags") or []],
                            salary_text=j.get("salary") or None,  # free text, e.g. "$80k-$100k"
                            remote=True,
                        ))
        except Exception as e:
            logger.error(f"Remotive API failed: {e}")
        return jobs

    @staticmethod
    def _arbeitnow(is_relevant) -> list[Job]:
        """Arbeitnow: mostly European jobs, both on-site and remote."""
        jobs: list[Job] = []
        try:
            res = requests.get("https://www.arbeitnow.com/api/job-board-api", timeout=settings.timeout)
            if res.ok:
                for j in res.json().get("data", []):
                    if is_relevant(j.get("title", "")):
                        loc = j.get("location") or ""
                        jobs.append(Job(
                            title=j.get("title", ""),
                            company=j.get("company_name", ""),
                            location=loc or "Unknown",
                            url=j.get("url", ""),
                            source="Arbeitnow",
                            source_id=j.get("slug") or None,
                            description=j.get("description", ""),
                            posted_at=parse_posted_at(j.get("created_at")),
                            employment_type=", ".join(j.get("job_types") or []) or None,
                            skills=[str(t) for t in j.get("tags") or []],
                            remote=bool(j.get("remote")) or is_remote_location(loc),
                        ))
        except Exception as e:
            logger.error(f"Arbeitnow API failed: {e}")
        return jobs

    @staticmethod
    def _himalayas(term: str) -> list[Job]:
        """Himalayas: full-text search over remote jobs, with structured salaries."""
        jobs: list[Job] = []
        for page in range(1, HIMALAYAS_MAX_PAGES + 1):
            params: dict[str, str | int] = {"q": term, "page": page}
            try:
                res = requests.get(
                    "https://himalayas.app/jobs/api/search",
                    params=params,
                    timeout=settings.timeout,
                )
                if not res.ok:
                    break
                page_jobs = res.json().get("jobs", [])
            except Exception as e:
                logger.error(f"Himalayas API failed: {e}")
                break
            for j in page_jobs:
                locs = j.get("locationRestrictions") or []
                loc_str = ", ".join(locs) if isinstance(locs, list) else str(locs)
                jobs.append(Job(
                    title=j.get("title", ""),
                    company=j.get("companyName", ""),
                    location=f"Remote ({loc_str})" if loc_str else "Remote",
                    url=j.get("applicationLink") or j.get("guid") or "",
                    source="Himalayas",
                    source_id=j.get("guid") or None,
                    description=j.get("description") or j.get("excerpt", ""),
                    posted_at=parse_posted_at(j.get("pubDate")),
                    salary_min=to_float(j.get("minSalary")),
                    salary_max=to_float(j.get("maxSalary")),
                    salary_currency=j.get("currency") or None,
                    salary_period=j.get("salaryPeriod") or None,
                    employment_type=j.get("employmentType") or None,
                    remote=True,
                ))
            if len(page_jobs) < HIMALAYAS_PAGE_SIZE:
                break
        return jobs
