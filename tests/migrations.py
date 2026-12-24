"""Verify reversible revisions on an empty new schema, never on application rows."""

import os
import subprocess
import sys
import uuid
from pathlib import Path

import psycopg
from dotenv import dotenv_values

env = dotenv_values(".env.qa")
assert env["DB_NAME"] == "assetdesk_qa" and env["DB_USER"] == "assetdesk_qa"
schema = "migration_test_" + uuid.uuid4().hex
with psycopg.connect(
    host="127.0.0.1",
    port=55432,
    user=env["DB_USER"],
    dbname=env["DB_NAME"],
    password=env["DB_PASSWORD"],
    autocommit=True,
) as db:
    db.execute(psycopg.sql.SQL("CREATE SCHEMA {}").format(psycopg.sql.Identifier(schema)))
    try:
        profile = {
            **os.environ,
            **env,
            "APP_ENV": "qa",
            "DB_HOST": "127.0.0.1",
            "DB_PORT": "55432",
            "PGOPTIONS": "-c search_path=" + schema,
        }
        for command, expected in [
            ("upgrade head", 17),
            ("downgrade base", 1),
            ("upgrade head", 17),
        ]:
            subprocess.run(
                [sys.executable, "-m", "alembic", *command.split()], env=profile, check=True
            )
            tables = db.execute(
                "SELECT count(*) FROM information_schema.tables WHERE table_schema=%s",
                (schema,),
            ).fetchone()[0]
            assert tables == expected, (command, tables)
            print(command, tables)
    finally:
        db.execute(
            psycopg.sql.SQL("DROP SCHEMA {} CASCADE").format(psycopg.sql.Identifier(schema))
        )

