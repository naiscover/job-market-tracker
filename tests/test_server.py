"""Call the tools the way an AI app does: through an MCP client, not as plain functions."""
import json
import pathlib
import re

import anyio
import psycopg
import pytest
from mcp import Client
from psycopg.conninfo import make_conninfo

from server import mcp
from tests.known_answers import SALARY_BY_SKILL, SEARCHES, TOP_SKILLS, TOTAL_JOBS, WEEKLY_POSTINGS

SCHEMA = pathlib.Path(__file__).parent.parent / "schema.sql"


def call(tool, **arguments):
    async def run():
        async with Client(mcp) as client:
            return await client.call_tool(tool, arguments)
    return anyio.run(run)


def error_text(result):
    assert result.is_error
    return result.content[0].text


@pytest.fixture
def server_db(reader_db, monkeypatch):
    """Point the server at the test database for one test."""
    monkeypatch.setenv("READER_DATABASE_URL", reader_db)


@pytest.fixture
def empty_db(reader_db, market_db, monkeypatch):
    """Make empty copies of the tables in their own schema and point the server there."""
    with psycopg.connect(market_db) as admin:
        admin.execute("DROP SCHEMA IF EXISTS no_data CASCADE")
        admin.execute("CREATE SCHEMA no_data")
        admin.execute("SET search_path = no_data")
        admin.execute(SCHEMA.read_text())
        admin.execute("GRANT USAGE ON SCHEMA no_data TO mcp_reader")
        admin.execute("GRANT SELECT ON ALL TABLES IN SCHEMA no_data TO mcp_reader")
    monkeypatch.setenv("READER_DATABASE_URL", make_conninfo(reader_db, options="-csearch_path=no_data"))


def test_tools_are_described_and_marked_read_only():
    async def run():
        async with Client(mcp) as client:
            return (await client.list_tools()).tools
    tools = anyio.run(run)
    assert [t.name for t in tools] == ["top_skills", "salary_by_skill", "skill_trend", "search_jobs"]
    assert all(t.description and t.annotations.read_only_hint for t in tools)


def test_top_skills(server_db):
    result = call("top_skills").structured_content
    assert {s["skill"]: s["postings"] for s in result["skills"]} == TOP_SKILLS
    assert result["total_postings"] == TOTAL_JOBS
    assert (result["first_posted"], result["last_posted"]) == ("2026-11-02", "2026-11-27")


def test_top_skills_order_and_limit(server_db):
    names = [s["skill"] for s in call("top_skills").structured_content["skills"]]
    # C# and C++ are tied, so they fall back to alphabetical order.
    assert names == ["Python", "SQL", "Java", "AWS", "React", "Go", "Docker", "C#", "C++"]
    assert [s["skill"] for s in call("top_skills", limit=3).structured_content["skills"]] == names[:3]


@pytest.mark.parametrize("limit", [0, -1, 51, 2.5, "ten", "1; DROP TABLE jobs", None])
def test_top_skills_rejects_bad_limits(server_db, limit):
    assert "limit" in error_text(call("top_skills", limit=limit))


def test_salary_by_skill(server_db):
    rows = call("salary_by_skill").structured_content["salaries"]
    assert {r["skill"]: (r["postings_with_salary"], r["average_salary"]) for r in rows} == SALARY_BY_SKILL
    assert [r["skill"] for r in rows] == ["AWS", "Java", "Python", "React", "SQL"]  # highest first
    assert call("salary_by_skill", limit=2).structured_content["salaries"] == rows[:2]


@pytest.mark.parametrize("skill, count, average", [
    ("python", 5, 110000),
    ("Docker", 2, None),  # too few salaries for a fair average
    ("Rust", 0, None),    # tracked, but no postings
])
def test_salary_for_one_skill(server_db, skill, count, average):
    [row] = call("salary_by_skill", skill=skill).structured_content["salaries"]
    assert (row["postings_with_salary"], row["average_salary"]) == (count, average)


@pytest.mark.parametrize("skill", [*WEEKLY_POSTINGS, "Rust"])
def test_skill_trend(server_db, skill):
    result = call("skill_trend", skill=skill).structured_content
    counts = WEEKLY_POSTINGS.get(skill, [0, 0, 0, 0])
    # 8 weeks is the default, but only 4 exist. Extra zeros would be made up.
    assert [w["week_starting"] for w in result["weeks"]] == ["2026-11-02", "2026-11-09", "2026-11-16", "2026-11-23"]
    assert [w["postings"] for w in result["weeks"]] == counts
    changes = [None] + [new - old for old, new in zip(counts, counts[1:])]
    assert [w["change_from_previous_week"] for w in result["weeks"]] == changes
    assert (result["collection_started"], result["latest_week_complete"]) == ("2026-11-09", True)


def test_skill_trend_returns_the_most_recent_weeks(server_db):
    weeks = call("skill_trend", skill="Python", weeks=2).structured_content["weeks"]
    assert [w["postings"] for w in weeks] == [2, 3]


def test_skill_trend_flags_an_unfinished_week(server_db, market_db):
    with psycopg.connect(market_db, autocommit=True) as admin:
        admin.execute("UPDATE jobs SET fetched_on = '2026-11-28' WHERE fetched_on = '2026-11-30'")
        try:
            result = call("skill_trend", skill="Python").structured_content
        finally:
            admin.execute("UPDATE jobs SET fetched_on = '2026-11-30' WHERE fetched_on = '2026-11-28'")
    assert result["latest_week_complete"] is False


@pytest.mark.parametrize("alias, skill", [
    ("PYTHON", "Python"), (" sql ", "SQL"), ("postgres", "PostgreSQL"), ("k8s", "Kubernetes"),
    ("golang", "Go"), ("c++", "C++"), ("node", "Node.js")])
def test_common_skill_spellings_work(server_db, alias, skill):
    assert call("skill_trend", skill=alias).structured_content["skill"] == skill


@pytest.mark.parametrize("filters, ids", SEARCHES)
def test_search_jobs(server_db, filters, ids):
    result = call("search_jobs", **filters).structured_content
    assert [j["id"] for j in result["jobs"]] == ids
    assert result["total_matches"] == len(ids)


def test_search_jobs_details_and_limit(server_db):
    result = call("search_jobs", limit=3).structured_content
    assert result["total_matches"] == TOTAL_JOBS and len(result["jobs"]) == 3
    [job] = call("search_jobs", keyword="Junior Data Analyst").structured_content["jobs"]
    assert job == {
        "id": 2001, "title": "Junior Data Analyst", "company": "Maple Data", "location": "Canada",
        "salary_min": 70000, "salary_max": 90000, "posted_on": "2026-11-02",
        "url": "https://example.com/2001", "skills": ["Python", "SQL"]}


@pytest.mark.parametrize("tool, arguments, expected", [
    ("salary_by_skill", {"limit": 0}, "limit"),
    ("salary_by_skill", {"limit": 51}, "limit"),
    ("salary_by_skill", {"skill": "COBOL"}, "Tracked skills: Python"),
    ("salary_by_skill", {"skill": "  "}, "skill"),
    ("skill_trend", {}, "skill"),
    ("skill_trend", {"skill": None}, "skill"),
    ("skill_trend", {"skill": "Python' OR '1'='1"}, "not a tracked skill"),
    ("skill_trend", {"skill": "Python, SQL"}, "not a tracked skill"),
    ("skill_trend", {"skill": "x" * 101}, "skill"),
    ("skill_trend", {"skill": "Python", "weeks": 1}, "weeks"),
    ("skill_trend", {"skill": "Python", "weeks": 53}, "weeks"),
    ("skill_trend", {"skill": "Python", "weeks": "many"}, "weeks"),
    ("search_jobs", {"limit": 0}, "limit"),
    ("search_jobs", {"limit": 26}, "limit"),
    ("search_jobs", {"keyword": ""}, "keyword"),
    ("search_jobs", {"keyword": "x" * 101}, "keyword"),
    ("search_jobs", {"keyword": "a\0b"}, "null characters"),
    ("search_jobs", {"location": 5}, "location"),
    ("search_jobs", {"skill": "COBOL"}, "Tracked skills: Python"),
    ("search_jobs", {"posted_since": "last week"}, "posted_since"),
    ("search_jobs", {"posted_since": "2026-02-30"}, "posted_since"),
    ("search_jobs", {"posted_before": "soon"}, "posted_before"),
    ("search_jobs", {"company": "Maple Data"}, "accepts: keyword"),  # an invented filter
    ("top_skills", {"location": "Canada"}, "accepts: limit"),
])
def test_bad_input_is_rejected_with_a_useful_message(server_db, tool, arguments, expected):
    assert expected in error_text(call(tool, **arguments))


@pytest.mark.parametrize("tool, arguments, expected", [
    ("top_skills", {}, {"total_postings": 0, "first_posted": None, "last_posted": None, "skills": []}),
    ("salary_by_skill", {}, {"min_postings_for_average": 3, "salaries": []}),
    ("skill_trend", {"skill": "Python"},
     {"skill": "Python", "collection_started": None, "latest_week_complete": None, "weeks": []}),
    ("search_jobs", {}, {"total_matches": 0, "jobs": []}),
])
def test_empty_database(empty_db, tool, arguments, expected):
    assert call(tool, **arguments).structured_content == expected


def test_database_down_gives_a_clear_error_without_secrets(monkeypatch):
    monkeypatch.setenv("READER_DATABASE_URL", "postgresql://mcp_reader:hunter2@127.0.0.1:1/jobs")
    message = error_text(call("top_skills"))
    assert "Check that PostgreSQL is running" in message
    assert "hunter2" not in message and "mcp_reader" not in message


def test_never_falls_back_to_the_admin_login(monkeypatch):
    monkeypatch.delenv("READER_DATABASE_URL")
    monkeypatch.setenv("DATABASE_URL", "postgresql://postgres:hunter2@localhost:5432/jobs")
    assert "READER_DATABASE_URL is not set" in error_text(call("top_skills"))


def test_skill_only_uses_tools_and_inputs_that_exist():
    async def run():
        async with Client(mcp) as client:
            return (await client.list_tools()).tools
    tools = anyio.run(run)
    skill = (SCHEMA.parent / ".claude/skills/weekly-job-summary/SKILL.md").read_text(encoding="utf-8")
    known = {t.name for t in tools}
    for t in tools:
        known |= set(t.input_schema["properties"]) | set(re.findall(r'"(\w+)": \{', json.dumps(t.output_schema)))
    assert set(re.findall(r"mcp__job-market-tracker__(\w+)", skill)) == {t.name for t in tools}
    assert set(re.findall(r"`(\w+)`", skill)) <= known
