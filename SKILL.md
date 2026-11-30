---
name: job-scrapy
description: Real-time job search across LinkedIn, Indeed, Glassdoor, ZipRecruiter and remote job boards (Remotive, Arbeitnow, Himalayas), with normalized and deduplicated results. Use when the user asks to find, list or compare current job openings by title, location, country, recency or remote-only.
version: 0.1.0
---

# Job Scrapy

Find live job postings instead of answering from stale training data. This skill bundles a small
Python package that searches several job sources at once, normalizes every posting into one model
(title, company, location, source, URL) and removes duplicates.

## When to use

- "Find Business Analyst jobs in Dubai posted in the last 24 hours"
- "Find remote Python jobs posted this week"
- "Find Data Analyst jobs in Chennai, India"

## Setup (once per session)

1. Python 3.10+ is required. Install dependencies from the bundled `requirements.txt`:
   `pip install -r requirements.txt pydantic pydantic-settings`
2. Optional: set environment variables to change limits (`JOB_SCRAPY_MAX_RESULTS`,
   `JOB_SCRAPY_TIMEOUT`, `JOB_SCRAPY_MAX_CONCURRENCY`, defaults 20 / 30 / 3). No API keys are
   needed for the default sources.

## How to run a search

Work from the skill folder (the one containing `server.py` and `src/`). Call the search service
directly with Python:

```bash
python -c "
from src.job_scrapy.services.search import search_all_jobs
jobs = search_all_jobs(query='Business Analyst', location='Dubai', country='UAE',
                       hours_old=24, remote=False, results_limit=20, sources_to_use=None)
for j in jobs:
    print(f'{j.title} | {j.company} | {j.location} | {j.source} | {j.url}')
"
```

Parameters:

| Parameter | Meaning | Default |
|---|---|---|
| `query` | Job title or keywords | required |
| `location` | City, state or `"Remote"` | `"Remote"` |
| `country` | Country for localization, e.g. `"UAE"`, `"India"` | `None` |
| `hours_old` | Only postings from the last N hours | `168` (7 days) |
| `remote` | Strictly remote roles only | `False` |
| `results_limit` | Maximum postings returned | `20` |
| `sources_to_use` | `["jobspy"]`, `["remote_api"]` or `None` for all | `None` |

For remote-only searches use `location="Remote", remote=True, sources_to_use=["remote_api"]`.

Alternatively, run `python server.py` to expose the same search as an MCP server over stdio with
the tools `search_jobs`, `search_remote_jobs` and `list_available_sources`.

## Presenting results

- Map the user's wording to parameters ("last 24 hours" → `hours_old=24`, "remote" → `remote=True`).
- Show results as a list or table: title, company, location, source, and the posting URL.
- If nothing is found, say so and suggest widening the time window, location or keywords.
- Never invent postings; only report what the search returned.

## Responsible use

The user is responsible for complying with each job platform's Terms of Service and robots.txt.
This skill does not bypass CAPTCHAs or anti-bot protections. Scraped boards (LinkedIn, Indeed,
Glassdoor) may rate-limit or return fewer results at times.
