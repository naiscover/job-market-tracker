# Job Market Tracker

Collects remote software job postings, stores them in PostgreSQL, and lets an AI assistant answer questions about them, such as "Which skills are most in demand?" and "What do AWS jobs pay?"

The assistant connects through an [MCP](https://modelcontextprotocol.io) server with four read-only tools. It never writes its own SQL and can't change the data.

**Stack:** Python, PostgreSQL, SQL, MCP Python SDK v2, pytest

## How it works

```mermaid
flowchart LR
    API[Remotive API] --> F[fetch.py] --> R[raw JSON files] --> L[load.py] --> DB[(PostgreSQL)]
    U[You] <--> AI[AI assistant]
    SK[Weekly summary skill] -.-> AI
    AI <-->|MCP| S[server.py<br>4 read-only tools]
    S <-->|read-only login| DB
```

- **Pipeline:** `fetch.py` saves the raw postings, and `load.py` cleans them, finds the skills in each one and loads the database. Running either one again is safe.
- **MCP server:** `server.py` offers four fixed questions the AI can ask. There is no AI inside it.
- **Agent:** the assistant reads your question, picks a tool, looks at the result and writes the answer.
- **Skill:** `.claude/skills/weekly-job-summary` tells the assistant how to write the weekly summary: which tools to call, the layout, and what not to claim.

## The tools

| Tool | What it answers | Limits |
|---|---|---|
| `top_skills` | Which skills appear in the most postings? | 50 skills |
| `salary_by_skill` | What is the average advertised salary for each skill? | No average with fewer than 3 salaries |
| `skill_trend` | How many new postings did a skill get each week? | 52 weeks |
| `search_jobs` | Which postings match a keyword, skill, location or date? | 25 postings, plus the total count |

## Setup

You need Python 3.11+ and PostgreSQL. This was built and tested on Windows with Python 3.13 and PostgreSQL 18.

**1. Install the packages and create two databases**

```bash
python -m venv .venv
.venv\Scripts\activate           # Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
createdb -U postgres jobs
createdb -U postgres jobs_test
```

**2. Add your settings:** copy `.env.example` to `.env` and fill in the passwords.

**3. Create the read-only login, then load today's postings**

```bash
python setup_reader.py
python fetch.py
python load.py
```

Run `fetch.py` and `load.py` regularly, ideally every day, to build up history.

**4. Connect an AI assistant**

For Claude Code, open this folder and approve the `job-market-tracker` server when asked. The connection is already set up in `.mcp.json`. On Mac or Linux, first change the command in that file to `.venv/bin/python`.

For other MCP apps, add a server that runs `.venv/Scripts/python.exe` with `server.py`, using full paths for both.

## Example questions

- Which skills appear in the most job postings?
- Do AWS jobs pay more than React jobs?
- Is demand for Python going up?
- Are there any junior jobs in Canada?
- Write this week's job market summary. (This uses the skill; in Claude Code you can also type `/weekly-job-summary`.)

## Safety

- **Read-only login:** the server connects as `mcp_reader`, which only has permission to read three tables. If the server had a bug, the database would still refuse to change them.
- **Fixed queries:** user input is always passed as a parameter, never pasted into the SQL.
- **Input checks:** wrong types, out-of-range numbers, untracked skills and made-up filters get an error the AI can act on.
- **Limits:** every tool caps its results, and queries stop after 5 seconds.
- **Untrusted text:** employers write the job titles, so one could contain instructions aimed at an AI. The tools tell the assistant to treat them as data. This lowers the risk but can't remove it; the read-only login limits the damage.

## Tests and evaluation

```bash
pytest
```

The tests rebuild `jobs_test` from 20 made-up postings and compare every tool with answers worked out by hand. They also cover bad input, an empty database, a stopped database, and attempts to write as `mcp_reader`.

A separate evaluation checks whether an AI gives correct answers *using* the tools. Claude Sonnet 5.6 passed 10 out of 10 questions, including some the data can't answer. That was a single run on a small dataset, so treat it as a first check, not proof of reliability. See the [questions](eval/questions.md) and [results](eval/results.md).

## Limitations

- **One source:** all postings are remote software jobs from Remotive, not the whole job market.
- **Early trends are unreliable:** Remotive only lists open jobs, so weeks before your first download are missing jobs that had already closed. Demand can look like it is rising when it isn't.
- **Salaries are rough:** many postings list none, currencies are not converted, and monthly pay is not converted to yearly.
- **Only 20 skills are tracked,** by matching words. "Python is not required" still counts as Python.
- **Closed jobs stay:** the database doesn't record when a posting closes.
- **`queries.sql` is simpler than the tools:** its weekly change skips weeks with no postings, and its junior query also matches words like "International".
- **It runs on one computer.** Sharing the server would need a hosted version with user logins.

## Files

| File | Purpose |
|---|---|
| `fetch.py`, `load.py`, `schema.sql` | Download, clean and store postings |
| `queries.sql` | The original analysis, for use without an AI |
| `server.py` | MCP server and tools |
| `reader.sql`, `setup_reader.py` | Read-only database login |
| `.claude/skills/weekly-job-summary/` | Weekly summary skill |
| `tests/`, `eval/` | Tests and AI evaluation |

## Roadmap

- [x] Daily collection, cleaning and loading
- [x] Analysis queries and tests
- [x] MCP server, weekly summary skill and evaluation
- [ ] Deploy to AWS: Lambda on an EventBridge schedule, raw files in S3, database on RDS
- [ ] Add Adzuna as a second source for more Canadian listings
