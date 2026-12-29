"""Check that the loaded test data really has the answers in known_answers.py."""
import datetime

import psycopg
import pytest

from tests.known_answers import SALARY_BY_SKILL, TOP_SKILLS, TOTAL_JOBS, WEEKLY_POSTINGS

FIRST_MONDAY = datetime.date(2026, 11, 2)


@pytest.fixture
def conn(market_db):
    with psycopg.connect(market_db) as c:
        yield c


def test_job_count(conn):
    assert conn.execute("SELECT COUNT(*) FROM jobs").fetchone() == (TOTAL_JOBS,)


def test_postings_per_skill(conn):
    rows = conn.execute(
        "SELECT s.name, COUNT(*) FROM job_skills js JOIN skills s ON s.id = js.skill_id GROUP BY s.name")
    assert dict(rows.fetchall()) == TOP_SKILLS


def test_weekly_postings(conn):
    rows = conn.execute(
        """SELECT s.name, j.posted_at::date FROM jobs j
           JOIN job_skills js ON js.job_id = j.id JOIN skills s ON s.id = js.skill_id""")
    weekly = {name: [0, 0, 0, 0] for name in WEEKLY_POSTINGS}
    for name, day in rows:
        weekly[name][(day - FIRST_MONDAY).days // 7] += 1
    assert weekly == WEEKLY_POSTINGS


def test_salaries(conn):
    rows = conn.execute(
        """SELECT s.name, COUNT(*), AVG((j.salary_min + j.salary_max) / 2.0) FROM jobs j
           JOIN job_skills js ON js.job_id = j.id JOIN skills s ON s.id = js.skill_id
           WHERE j.salary_min IS NOT NULL GROUP BY s.name HAVING COUNT(*) >= 3""")
    assert {name: (n, avg) for name, n, avg in rows} == SALARY_BY_SKILL
