import logging

from mcp.server.fastmcp import FastMCP

# Configure logging before importing local modules
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

from src.job_scrapy.models import Job
from src.job_scrapy.normalizer import make_snippet
from src.job_scrapy.services.search import search_all_jobs
from src.job_scrapy.sponsors import uk_sponsor_register

# Create a FastMCP server
mcp = FastMCP("Job Scraper")


def format_salary(job: Job) -> str | None:
    """Render salary as e.g. 'GBP 45,000 – 55,000 / yearly', or the free-text salary."""
    if job.salary_min or job.salary_max:
        lo = f"{job.salary_min:,.0f}" if job.salary_min else "?"
        hi = f"{job.salary_max:,.0f}" if job.salary_max else None
        amount = f"{lo} – {hi}" if hi and hi != lo else lo
        currency = f"{job.salary_currency} " if job.salary_currency else ""
        period = f" / {job.salary_period}" if job.salary_period else ""
        return f"{currency}{amount}{period}"
    return job.salary_text


def format_job(job: Job) -> str:
    """Render one job as a markdown block."""
    md = f"### {job.title} at {job.company}\n"
    remote_tag = " (remote)" if job.remote and "remote" not in job.location.lower() else ""
    md += f"- **Location**: {job.location}{remote_tag}\n"
    if job.posted_at:
        md += f"- **Posted**: {job.posted_at.date().isoformat()}\n"
    salary = format_salary(job)
    if salary:
        md += f"- **Salary**: {salary}\n"
    if job.employment_type:
        md += f"- **Type**: {job.employment_type}\n"
    if job.uk_visa_sponsor:
        routes = ", ".join(job.sponsor_routes) or "licensed"
        md += f"- **UK visa sponsor**: Yes ({routes})\n"
    md += f"- **Source**: {job.source}\n"
    if job.url:
        md += f"- **URL**: {job.url}\n"
    snippet = make_snippet(job.description)
    if snippet:
        md += f"- **Summary**: {snippet}\n"
    return md


@mcp.tool()
def search_jobs(
    query: str,
    location: str = "Remote",
    country: str | None = None,
    hours_old: int = 168,
    remote: bool = False,
    results_limit: int = 20,
    sources: list[str] | None = None,
    uk_visa_sponsor_only: bool = False,
) -> str:
    """
    Search for jobs across LinkedIn, Indeed, Glassdoor, ZipRecruiter and remote job boards.
    Results are deduplicated and sorted newest first, with salary, posting date and a summary
    where the source provides them.

    Args:
        query: Job title or keywords (e.g., "Business Analyst", "Python Developer").
        location: City, State, or "Remote". Defaults to "Remote".
        country: Optional country parameter for accurate localization (e.g., "UK", "UAE", "India").
        hours_old: Filter jobs posted in the last X hours (default 168 = 7 days).
        remote: If true, filters for strictly remote jobs.
        results_limit: Maximum number of jobs to return.
        sources: Optional list of sources to restrict search (e.g., ["jobspy", "remote_api"]).
        uk_visa_sponsor_only: If true, keep only employers on the official UK Home Office
            Register of Licensed Sponsors (i.e. companies that can sponsor a UK work visa).
    """
    try:
        jobs = search_all_jobs(
            query=query,
            location=location,
            country=country,
            hours_old=hours_old,
            remote=remote,
            results_limit=results_limit,
            sources_to_use=sources,
            uk_visa_sponsor_only=uk_visa_sponsor_only,
        )

        if not jobs:
            extra = " at UK licensed visa sponsors" if uk_visa_sponsor_only else ""
            return f"No jobs found for '{query}' in '{location}'{extra}."

        return "\n".join(format_job(job) for job in jobs)
    except Exception as e:
        logger.error(f"Search failed: {e}")
        return f"An error occurred during search: {e!s}"


@mcp.tool()
def search_remote_jobs(query: str, results_limit: int = 20) -> str:
    """
    Specifically search for strictly remote jobs across all available remote APIs.

    Args:
        query: Job title or keywords (e.g., "Data Analyst").
        results_limit: Maximum number of jobs to return.
    """
    return search_jobs(
        query=query, location="Remote", remote=True, results_limit=results_limit,
        sources=["remote_api"],
    )


@mcp.tool()
def check_uk_visa_sponsor(companies: list[str]) -> str:
    """
    Check whether companies are on the UK Home Office Register of Licensed Sponsors, i.e. are
    licensed to sponsor UK work visas (Skilled Worker, Global Business Mobility, etc.).
    Matching is on the normalized legal name, so try the company's full registered name if a
    well-known employer is not found.

    Args:
        companies: One or more company names (e.g., ["Deloitte LLP", "Monzo Bank"]).
    """
    try:
        lines = []
        for name in companies:
            routes = uk_sponsor_register.lookup(name)
            if routes is None:
                lines.append(f"- **{name}**: not found on the UK sponsor register")
            else:
                lines.append(f"- **{name}**: licensed sponsor ({', '.join(routes) or 'route n/a'})")
        return "\n".join(lines)
    except Exception as e:
        logger.error(f"Sponsor lookup failed: {e}")
        return f"Could not load the UK sponsor register: {e!s}"


@mcp.tool()
def list_available_sources() -> str:
    """List the job boards and data sources currently supported by Job Scrapy."""
    sources = [
        "- **JobSpy**: Scrapes LinkedIn, Indeed, Glassdoor, and ZipRecruiter.",
        "- **Remote APIs**: Remotive, Arbeitnow, and Himalayas.",
        "- **UK Register of Licensed Sponsors** (GOV.UK): visa-sponsor checks for employers.",
    ]
    return "\n".join(sources)


if __name__ == "__main__":
    # Run the server using stdio transport (compatible with Claude, Antigravity, etc.)
    mcp.run(transport='stdio')
