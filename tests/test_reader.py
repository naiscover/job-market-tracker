"""Prove that mcp_reader can read the job data but can't change it."""
import psycopg
import pytest
from psycopg.errors import InsufficientPrivilege, ReadOnlySqlTransaction

from tests.known_answers import TOTAL_JOBS

WRITES = [
    "INSERT INTO skills (name) VALUES ('Hacking')",
    "UPDATE jobs SET title = 'changed'",
    "DELETE FROM jobs",
    "TRUNCATE jobs CASCADE",
    "DROP TABLE job_skills",
    "ALTER TABLE jobs ADD COLUMN extra TEXT",
    "CREATE TABLE extra (id INTEGER)",
    "CREATE TEMP TABLE extra (id INTEGER)",
    "SELECT lo_create(0)",
    "SELECT lo_creat(-1)",
    "SELECT lo_from_bytea(0, 'data')",
]


@pytest.fixture
def reader(reader_db):
    with psycopg.connect(reader_db, autocommit=True) as conn:
        yield conn


def test_can_read_every_table(reader):
    assert reader.execute("SELECT COUNT(*) FROM jobs").fetchone() == (TOTAL_JOBS,)
    assert reader.execute("SELECT COUNT(*) FROM skills").fetchone()[0] > 0
    assert reader.execute("SELECT COUNT(*) FROM job_skills").fetchone()[0] > 0


def test_sessions_start_read_only_with_a_time_limit(reader):
    with pytest.raises(ReadOnlySqlTransaction):
        reader.execute("DELETE FROM jobs")
    assert reader.execute("SHOW statement_timeout").fetchone() == ("5s",)


@pytest.mark.parametrize("statement", WRITES)
def test_writes_fail_even_with_read_only_mode_off(reader, statement):
    reader.execute("SET default_transaction_read_only = off")
    with pytest.raises(InsufficientPrivilege):
        reader.execute(statement)


def test_has_no_admin_powers(reader):
    assert reader.execute(
        """SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls
           FROM pg_roles WHERE rolname = current_user""").fetchone() == (False,) * 5


def test_cannot_give_itself_more_access(reader):
    reader.execute("SET default_transaction_read_only = off")
    # PostgreSQL only warns here instead of raising an error, so check the result.
    reader.execute("GRANT ALL ON jobs TO mcp_reader")
    for privilege in ("INSERT", "UPDATE", "DELETE", "TRUNCATE"):
        assert reader.execute(
            "SELECT has_table_privilege('jobs', %s)", (privilege,)).fetchone() == (False,)
    with pytest.raises(InsufficientPrivilege):
        reader.execute("SET ROLE postgres")
