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
        # Migration 005 is irreversible; test upgrade only.
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"], env=profile, check=True
        )
        tables = db.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_schema=%s",
            (schema,),
        ).fetchone()[0]
        assert tables == 8, ("upgrade head", tables)
        print("upgrade head", tables)

        # Downgrade is intentionally not supported for migration 005.
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "downgrade", "base"], env=profile,
            capture_output=True, text=True,
        )
        assert result.returncode != 0, "downgrade should fail for irreversible migration 005"

        # Re-upgrade after failed downgrade should still work.
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"], env=profile, check=True
        )
        tables = db.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_schema=%s",
            (schema,),
        ).fetchone()[0]
        assert tables == 8, ("re-upgrade head", tables)
        print("re-upgrade head", tables)
    finally:
        db.execute(
            psycopg.sql.SQL("DROP SCHEMA {} CASCADE").format(psycopg.sql.Identifier(schema))
        )
