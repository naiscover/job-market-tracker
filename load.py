"""Clean raw JSON files and load them into PostgreSQL. Safe to rerun: duplicates are skipped."""
import datetime
import json
import os
import pathlib
import re
import sys

import psycopg
from dotenv import load_dotenv

RAW_DIR = pathlib.Path(__file__).parent / "raw"

SKILLS = {
    "Python": r"\bpython\b",
    "SQL": r"\bsql\b",
    "PostgreSQL": r"\bpostgres(ql)?\b",
    "AWS": r"\baws\b|amazon web services",
    "Azure": r"\bazure\b",
    "GCP": r"\bgcp\b|google cloud",
    "Docker": r"\bdocker\b",
    "Kubernetes": r"\bkubernetes\b|\bk8s\b",
    "Java": r"\bjava\b(?!script)",
    "JavaScript": r"\bjavascript\b",
    "TypeScript": r"\btypescript\b",
    "React": r"\breact\b",
    "Node.js": r"\bnode(\.js)?\b",
    "C#": r"\bc#",
    "C++": r"\bc\+\+",
    "Go": r"\bgolang\b",
    "Rust": r"\brust\b",
    "Git": r"\bgit\b",
    "Linux": r"\blinux\b",
    "Spark": r"\bspark\b",
}
SKILL_PATTERNS = {name: re.compile(p, re.I) for name, p in SKILLS.items()}


def parse_salary(text):
    """'$70k - $85k' -> (70000, 85000). Returns (None, None) if no number is found."""
    # shortcut: ignores currency and hourly/monthly rates; normalize those if you add non-USD sources
    nums = []
    for value, k in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s*(k)?", text or "", re.I):
        n = float(value.replace(",", "")) * (1000 if k else 1)
        if n >= 1000:
            nums.append(int(n))
    if not nums:
        return None, None
    return min(nums), max(nums)


def extract_skills(*texts):
    blob = " ".join(t for t in texts if t)
    blob = re.sub(r"<[^>]+>", " ", blob)
    return sorted(name for name, pat in SKILL_PATTERNS.items() if pat.search(blob))


def load_file(conn, path):
    jobs = json.loads(path.read_text())
    try:
        fetched_on = datetime.date.fromisoformat(path.stem)
    except ValueError:
        fetched_on = datetime.date.today()
    added = 0
    for j in jobs:
        lo, hi = parse_salary(j.get("salary"))
        cur = conn.execute(
            """INSERT INTO jobs (id, title, company, location, category, salary_min, salary_max,
                                 url, posted_at, fetched_on)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (id) DO NOTHING""",
            (j["id"], j["title"], j["company_name"], j.get("candidate_required_location"),
             j.get("category"), lo, hi, j.get("url"), j.get("publication_date"), fetched_on),
        )
        if cur.rowcount == 0:
            continue
        added += 1
        for skill in extract_skills(j["title"], j.get("description"), " ".join(j.get("tags", []))):
            conn.execute(
                """WITH s AS (INSERT INTO skills (name) VALUES (%s)
                              ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name RETURNING id)
                   INSERT INTO job_skills (job_id, skill_id) SELECT %s, id FROM s
                   ON CONFLICT DO NOTHING""",
                (skill, j["id"]),
            )
    return added


def main(paths):
    with psycopg.connect(os.environ.get("DATABASE_URL", "dbname=jobs")) as conn:
        conn.execute((pathlib.Path(__file__).parent / "schema.sql").read_text())
        for path in paths:
            print(f"{path.name}: {load_file(conn, path)} new jobs")


if __name__ == "__main__":
    load_dotenv(pathlib.Path(__file__).parent / ".env")
    main([pathlib.Path(p) for p in sys.argv[1:]] or sorted(RAW_DIR.glob("*.json")))
