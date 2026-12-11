# Job Market Tracker

A data pipeline that collects software job postings every day, stores them in PostgreSQL, and uses SQL to track which skills employers ask for and what they pay.

**Stack:** Python, PostgreSQL, SQL (window functions, many-to-many schema). AWS deployment planned (Lambda + EventBridge + S3 + RDS).

## How it works

```
Remotive API --> fetch.py --> raw/YYYY-MM-DD.json --> load.py --> PostgreSQL --> queries.sql
                (daily)       (untouched raw data)    (clean,      (jobs, skills,  (trends,
                                                       dedupe)      job_skills)     salaries)
```

1. **fetch.py** downloads today's software-dev postings and saves the raw JSON, so the data can be reprocessed if the cleaning logic changes.
2. **load.py** parses salary ranges, extracts skills from titles, tags and descriptions, and inserts everything. Rerunning it is safe: existing postings are skipped.
3. **queries.sql** answers the questions: top skills, average salary by skill, week-over-week demand, and who hires juniors.

## Schema

- `jobs`: one row per posting (title, company, location, salary range, dates)
- `skills`: one row per skill
- `job_skills`: links them (many-to-many)

## Setup

Needs Python 3.10+ and PostgreSQL.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
createdb jobs
```

If your database isn't the local default, set `DATABASE_URL`, for example `postgresql://user:password@localhost/jobs`.

## Run

```bash
python fetch.py                  # saves raw/<today>.json
python load.py                   # loads every file in raw/ (or pass specific files)
psql -d jobs -f queries.sql      # see the results
pytest                           # run the tests
```

Try it without the API: `python load.py tests/sample.json`.

Run `fetch.py` and `load.py` once a day to build up history; trends get interesting after a few weeks.

## Roadmap

- [x] Daily collection, raw storage, cleaning, and loading
- [x] Analysis queries and tests
- [ ] Deploy to AWS: Lambda on an EventBridge schedule, raw files in S3, database on RDS
- [ ] Weekly summary email or a small results page
- [ ] Add Adzuna as a second source for more Canadian listings
