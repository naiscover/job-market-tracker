import os
import pathlib

import psycopg
import pytest
from dotenv import load_dotenv
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from load import load_file
from setup_reader import setup_reader

ROOT = pathlib.Path(__file__).parent.parent
load_dotenv(ROOT / ".env")


@pytest.fixture(scope="session")
def market_db():
    """Rebuild the test database from market_jobs.json and return its URL."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    with psycopg.connect(url) as conn:
        # This fixture deletes tables, so never let it run on the real database.
        if not conn.info.dbname.endswith("_test"):
            pytest.fail(f"Refusing to wipe {conn.info.dbname!r}: the name must end in _test")
        conn.execute("DROP TABLE IF EXISTS job_skills, skills, jobs")
        conn.execute((ROOT / "schema.sql").read_text())
        load_file(conn, ROOT / "tests" / "market_jobs.json")
        # Pretend each week was collected the Monday after it, so results never depend on today.
        conn.execute("UPDATE jobs SET fetched_on = DATE_TRUNC('week', posted_at)::date + 7")
    return url


@pytest.fixture(scope="session")
def reader_db(market_db):
    """Give mcp_reader access to the test database and return its connection string."""
    reader_url = os.environ.get("READER_DATABASE_URL")
    if not reader_url:
        pytest.skip("READER_DATABASE_URL is not set")
    password = conninfo_to_dict(reader_url)["password"]
    with psycopg.connect(market_db) as conn:
        setup_reader(conn, password)
    return make_conninfo(market_db, user="mcp_reader", password=password)
