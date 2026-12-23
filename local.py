"""Provision an isolated Windows development cluster and control local services."""

import json
import os
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

import psycopg
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
store = ROOT / ".local"
store.mkdir(exist_ok=True)
data = store / "postgres"


def pg(tool, *args, check=True):
    exe = shutil.which(tool) or next(
        Path("C:/Program Files/PostgreSQL").glob("*/bin/" + tool + ".exe"), None
    )
    if not exe:
        raise SystemExit("Install PostgreSQL with command line tools first.")
    return subprocess.run(
        [str(exe), *args], check=check, creationflags=subprocess.CREATE_NO_WINDOW
    )


def init():
    pw = store / "cluster.key"
    if not pw.exists() and not data.exists():
        pw.write_text(secrets.token_urlsafe(36))
    if not data.exists():
        pg(
            "initdb",
            "-D",
            data,
            "-U",
            "asset_local",
            "--auth=scram-sha-256",
            "--pwfile",
            pw,
            "-E",
            "UTF8",
            "--locale=C",
        )
    if pg("pg_ctl", "status", "-D", data, check=False).returncode:
        pg(
            "pg_ctl",
            "-D",
            data,
            "-l",
            store / "database.log",
            "-o",
            "-p 55432 -h 127.0.0.1",
            "-w",
            "start",
        )
    with psycopg.connect(
        host="127.0.0.1",
        port=55432,
        user="asset_local",
        password=pw.read_text().strip(),
        dbname="postgres",
        autocommit=True,
    ) as conn:
        for profile, port in [("dev", 5173), ("qa", 5174)]:
            name = "assetdesk_" + profile
            path = Path(".env." + profile)
            if not path.exists():
                with path.open("x") as out:
                    out.write(
                        f"APP_ENV={profile}\nDB_HOST=127.0.0.1\nDB_PORT=55432\nDB_NAME={name}\nDB_USER={name}\nDB_PASSWORD={secrets.token_urlsafe(36)}\nSECRET_KEY={secrets.token_urlsafe(48)}\nORIGIN=http://127.0.0.1:{port}\n"
                    )
            config = dotenv_values(path)
            if (
                config.get("DB_NAME") != name
                or config.get("DB_USER") != name
                or config.get("DB_PORT") != "55432"
                or config.get("DB_HOST") != "127.0.0.1"
            ):
                raise SystemExit(
                    "Local profile already exists with different database settings. Preserved."
                )
            if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (name,)).fetchone():
                conn.execute(
                    psycopg.sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                        psycopg.sql.Identifier(name),
                        psycopg.sql.Literal(config["DB_PASSWORD"]),
                    )
                )
            if not conn.execute(
                "SELECT 1 FROM pg_database WHERE datname=%s", (name,)
            ).fetchone():
                conn.execute(
                    psycopg.sql.SQL("CREATE DATABASE {} OWNER {}").format(
                        *[psycopg.sql.Identifier(name)] * 2
                    )
                )
                conn.execute(
                    psycopg.sql.SQL("REVOKE CONNECT ON DATABASE {} FROM PUBLIC").format(
                        psycopg.sql.Identifier(name)
                    )
                )


if __name__ == "__main__":
    if sys.argv[1] == "init":
        init()
    elif sys.argv[1] == "stopdb":
        pg("pg_ctl", "-D", data, "-m", "fast", "-w", "stop")
