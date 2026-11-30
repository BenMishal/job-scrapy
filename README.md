# Job Scrapy

An open-source MCP server for real-time job discovery across multiple job sources, with a built-in **UK visa-sponsor check** against the official Home Office register.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Demo
Watch the MCP server in action:
<img width="1152" height="648" alt="download (1)" src="https://github.com/user-attachments/assets/3aa8f082-a196-4d95-b1a3-2e5c8015cc5a" />



## Why Job Scrapy?
AI agents and LLMs are incredibly powerful, but their training data is static. If an AI is asked to "find jobs," it relies on outdated web data or hallucinates. **Job Scrapy** solves this by providing a Model Context Protocol (MCP) server that empowers AI agents to execute real-time searches across major job boards and remote APIs, ensuring accurate, up-to-the-minute job discovery.

## Features
- **Unified Job Model**: Normalizes disparate job postings into a consistent, strongly-typed format.
- **Robust Deduplication**: Intelligently removes duplicate listings using composite keys and URLs.
- **Concurrent Scraping**: Orchestrates searches across multiple sources simultaneously for speed.
- **Rich Results, Newest First**: Salary, posting date, job type and a short summary for every posting, where the source provides them.
- **UK Visa-Sponsor Filter**: Keep only employers on the UK Home Office [Register of Licensed Sponsors](https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers), or check any company directly. The register is downloaded from GOV.UK and cached for a day.
- **MCP Native**: Exposes clean, descriptive tools that Claude, Antigravity, and other agents can consume natively via `stdio`.

## Architecture

```mermaid
graph TD
    A[AI Agent / LLM] -->|MCP Protocol| B(Job Scrapy Server)
    B --> C{Orchestrator & Deduplicator}
    C --> D[JobSpy Source]
    C --> E[Remote APIs Source]
    C --> S[UK Sponsor Register]
    
    D -->|Scrapes| F(LinkedIn, Indeed, Glassdoor)
    E -->|Queries| G(Himalayas, Remotive, Arbeitnow)
    S -->|GOV.UK CSV| H
    
    F --> H[Normalized Job Model]
    G --> H
    H --> B
```

## Supported Sources

**Implemented:**
- JobSpy (LinkedIn, Indeed, Glassdoor, ZipRecruiter)
- Remote APIs (Himalayas search, Remotive, Arbeitnow)
- UK Register of Licensed Sponsors (GOV.UK) for visa-sponsor checks

## MCP Tools
- `search_jobs`: search all sources; set `uk_visa_sponsor_only=true` to keep only licensed UK sponsors.
- `search_remote_jobs`: remote-only search across the remote boards.
- `check_uk_visa_sponsor`: check whether companies can sponsor UK work visas, and on which routes.
- `list_available_sources`: list supported sources.

## Installation

```bash
git clone https://github.com/BenMishal/job-scrapy.git
cd job-scrapy
pip install -r requirements.txt
```

*(Note: Docker is supported via the included `Dockerfile` but is not mandatory for normal usage).*

## Environment Variables
Copy the `.env.example` file to `.env`:
```bash
cp .env.example .env
```
No API keys are needed. You can tune limits and the cache folder there. **Never commit your `.env` file to version control.**

## Connecting to AI Agents

### Claude Desktop
Add this to your `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "job-scrapy": {
      "command": "/path/to/your/python/environment/bin/python",
      "args": ["/path/to/job-scrapy/server.py"]
    }
  }
}
```

### Antigravity
Add this to your Antigravity `mcp_config.json`:
```json
{
  "mcpServers": {
    "job_scrapy": {
      "command": "/path/to/your/python/environment/bin/python",
      "args": ["/path/to/job-scrapy/server.py"]
    }
  }
}
```

## MCP Usage / Example Prompts
Once connected, try asking your AI:
- *"Find Business Analyst jobs in Dubai posted in the last 24 hours"*
- *"Find remote Python jobs posted in the last 24 hours"*
- *"Find Data Analyst jobs in Chennai"*
- *"Find Data Analyst jobs in London from the last 3 days at companies that can sponsor a visa"*
- *"Can Monzo, Deloitte and Revolut sponsor a UK Skilled Worker visa?"*

## Development & Testing
This project uses `pytest` for testing, `ruff` for linting, and `mypy` for type checking.

```bash
pip install -e ".[dev]"
pytest tests/
ruff check .
mypy src/job_scrapy
```

**Testing the Server Manually:**
```bash
npx @modelcontextprotocol/inspector mcp dev server.py
```

## Responsible Use
This project is an automation tool. Users are responsible for complying with the Terms of Service, robots.txt policies, and applicable laws of the job platforms they access. We do not implement CAPTCHA bypassing or anti-bot evasion techniques designed to defeat access controls.

## License
MIT License. See `LICENSE` for details.
