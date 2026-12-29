"""Create the read-only database user from READER_DATABASE_URL. Safe to rerun."""
import os
import pathlib

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

ROOT = pathlib.Path(__file__).parent


def setup_reader(conn, password):
    conn.execute((ROOT / "schema.sql").read_text())
    conn.execute((ROOT / "reader.sql").read_text())
    # ALTER ROLE can't take a query parameter, so let psycopg quote the password safely.
    conn.execute(sql.SQL("ALTER ROLE mcp_reader PASSWORD {}").format(sql.Literal(password)))


if __name__ == "__main__":
    load_dotenv(ROOT / ".env")
    reader = conninfo_to_dict(os.environ["READER_DATABASE_URL"])
    if reader.get("user") != "mcp_reader" or not reader.get("password"):
        raise SystemExit("READER_DATABASE_URL must use the user mcp_reader and include a password")
    with psycopg.connect(os.environ.get("DATABASE_URL", "dbname=jobs")) as conn:
        setup_reader(conn, reader["password"])
        print(f"mcp_reader can now read {conn.info.dbname}")
