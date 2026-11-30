---
name: job-scrapy
description: Real-time job search across LinkedIn, Indeed, Glassdoor, ZipRecruiter and remote job boards (Himalayas, Remotive, Arbeitnow), with salary, posting date and a summary for each job, sorted newest first. Can keep only employers licensed to sponsor UK work visas, checked against the official UK Home Office sponsor register. Use when the user asks to find, list or compare current job openings by title, location, country, recency, remote-only or visa sponsorship, or asks whether a company can sponsor a UK visa.
version: 0.2.0
---

# Job Scrapy

Find live job postings instead of answering from stale training data. This skill bundles a small
Python package that searches several job sources at once, normalizes every posting into one model
(title, company, location, salary, posting date, summary, source, URL), removes duplicates and
sorts the results newest first.

It can also check employers against the **UK Home Office Register of Licensed Sponsors** (the
official list of companies allowed to sponsor UK work visas, downloaded from GOV.UK and cached for
a day), so job seekers who need a visa only see employers who can actually sponsor one.

## When to use

- "Find Business Analyst jobs in Dubai posted in the last 24 hours"
- "Find remote Python jobs posted this week"
- "Find Data Analyst jobs in London at companies that sponsor visas"
- "Can Monzo, Deloitte and Revolut sponsor a UK Skilled Worker visa?"

## Setup (once per session)

1. Python 3.10+ is required. Install dependencies from the bundled `requirements.txt`:
   `pip install -r requirements.txt`
2. Optional environment variables: `JOB_SCRAPY_MAX_RESULTS`, `JOB_SCRAPY_TIMEOUT`,
   `JOB_SCRAPY_MAX_CONCURRENCY` (defaults 20 / 30 / 3) and `JOB_SCRAPY_CACHE_DIR` (default
   `~/.cache/job-scrapy`, where the sponsor register is cached). No API keys are needed.

## How to run a search

Work from the skill folder (the one containing `server.py` and `src/`). `server.py` formats
results as markdown, so the simplest way is to call its functions directly:

```bash
python -c "
import server
print(server.search_jobs(query='Data Analyst', location='London', country='UK',
                         hours_old=72, results_limit=20, uk_visa_sponsor_only=True))
"
```

Parameters of `search_jobs`:

| Parameter | Meaning | Default |
|---|---|---|
| `query` | Job title or keywords | required |
| `location` | City, state or `"Remote"` | `"Remote"` |
| `country` | Country for localization, e.g. `"UK"`, `"UAE"`, `"India"` | `None` |
| `hours_old` | Only postings from the last N hours | `168` (7 days) |
| `remote` | Strictly remote roles only | `False` |
| `results_limit` | Maximum postings returned | `20` |
| `sources` | `["jobspy"]`, `["remote_api"]` or `None` for all | `None` |
| `uk_visa_sponsor_only` | Keep only employers on the UK sponsor register | `False` |

Other functions:

- `server.search_remote_jobs(query, results_limit=20)`: remote-only jobs from the remote boards.
- `server.check_uk_visa_sponsor(["Deloitte LLP", "Monzo Bank"])`: whether each company is a
  licensed UK sponsor, and for which visa routes (e.g. Skilled Worker).

For structured data instead of markdown, use
`from src.job_scrapy.services.search import search_all_jobs` (same parameters, with `sources`
named `sources_to_use`); it returns `Job` objects.

Alternatively, run `python server.py` to expose the same tools as an MCP server over stdio:
`search_jobs`, `search_remote_jobs`, `check_uk_visa_sponsor` and `list_available_sources`.

## Presenting results

- Map the user's wording to parameters ("last 24 hours" → `hours_old=24`, "remote" →
  `remote=True`, "visa sponsorship" / "sponsors visas" in the UK → `uk_visa_sponsor_only=True`).
- Show results as a list or table: title, company, location, salary (when present), posting date,
  visa-sponsor status (when checked) and the posting URL.
- The sponsor check matches the company's name to the register exactly (ignoring "Ltd", "PLC" and
  similar). A company not found may still sponsor under a different legal name; say so rather than
  stating it cannot sponsor. Being on the register means the employer *can* sponsor, not that this
  particular role is offered with sponsorship, so tell the user to confirm with the employer.
- The sponsor filter drops many postings, so if few results remain, suggest a wider time window
  or location.
- If nothing is found, say so and suggest widening the time window, location or keywords.
- Never invent postings; only report what the search returned.

## Responsible use

The user is responsible for complying with each job platform's Terms of Service and robots.txt.
This skill does not bypass CAPTCHAs or anti-bot protections. Scraped boards (LinkedIn, Indeed,
Glassdoor, ZipRecruiter) may rate-limit or return fewer results at times. Remotive's free feed is
small and delayed by 24 hours.
