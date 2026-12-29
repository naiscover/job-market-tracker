"""Let an AI without MCP support use the real server on the test data. Logs every call.

    python eval/call_tool.py                          list the tools
    python eval/call_tool.py top_skills '{"limit": 3}'  call one
"""
import json
import os
import pathlib
import sys

import anyio
from dotenv import load_dotenv
from mcp import Client, StdioServerParameters
from psycopg.conninfo import conninfo_to_dict, make_conninfo

ROOT = pathlib.Path(__file__).parent.parent
load_dotenv(ROOT / ".env")


async def main(tool=None, arguments="{}"):
    test_db = conninfo_to_dict(os.environ["TEST_DATABASE_URL"])["dbname"]
    env = {**os.environ, "READER_DATABASE_URL": make_conninfo(os.environ["READER_DATABASE_URL"], dbname=test_db)}
    server = StdioServerParameters(command=sys.executable, args=[str(ROOT / "server.py")], env=env)
    async with Client(server) as client:
        if tool is None:
            for t in (await client.list_tools()).tools:
                print(json.dumps({"name": t.name, "description": t.description, "input": t.input_schema}, indent=1))
            return
        result = await client.call_tool(tool, json.loads(arguments))
        print(result.content[0].text)
        with open(ROOT / "eval" / "calls.log", "a", encoding="utf-8") as log:
            log.write(f"{tool} {arguments}{' -> error' if result.is_error else ''}\n")


anyio.run(main, *sys.argv[1:])
