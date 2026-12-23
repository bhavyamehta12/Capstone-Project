"""Windows launcher. Run with the project virtual environment."""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
parser = argparse.ArgumentParser()
parser.add_argument("--qa", action="store_true")
parser.add_argument("--stop", action="store_true")
parser.add_argument("--restart", action="store_true")
args = parser.parse_args()
profile = "qa" if args.qa else "dev"
api, ui = (8001, 5174) if args.qa else (8000, 5173)
os.environ.update(APP_ENV=profile, API_TARGET=f"http://127.0.0.1:{api}")
url = f"http://127.0.0.1:{ui}"
local = Path(".local")
local.mkdir(exist_ok=True)


def stop_owned(kind):
    stamp = local / f"{profile}-{kind}.json"
    if stamp.exists():
        info = json.loads(stamp.read_text(encoding="utf-8-sig"))
        pid = int(info["pid"])
        born = int(info["time"])
        script = f"$p=Get-Process -Id {pid} -ErrorAction SilentlyContinue; if ($p -and $p.StartTime.ToFileTimeUtc() -eq {born}) {{Stop-Process -Id $p.Id -ErrorAction Stop; $p.WaitForExit()}}; exit 0"
        subprocess.run(["powershell.exe", "-NoProfile", "-Command", script], check=True)


def launch(kind, cmd, cwd):
    with (local / f"{profile}-{kind}.log").open("wb") as log:
        process = subprocess.Popen(
            cmd,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    born = subprocess.check_output(
        [
            "powershell.exe",
            "-NoProfile",
            "-Command",
            f"(Get-Process -Id {process.pid}).StartTime.ToFileTimeUtc()",
        ],
        text=True,
    ).strip()
    (local / f"{profile}-{kind}.json").write_text(json.dumps(dict(pid=process.pid, time=born)))


if args.stop or args.restart:
    for service in ("ui", "api"):
        stop_owned(service)
if args.stop:
    sys.exit(0)
node = shutil.which("node")
if not node or not Path("frontend/node_modules/vite/bin/vite.js").exists():
    sys.exit("Install Node and run npm.cmd ci in frontend.")
for port in (api, ui):
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", port)) == 0:
            sys.exit(f"Port {port} occupied. Use --restart for AssetDesk.")
py = sys.executable
for command in [["local.py", "init"], ["-m", "alembic", "upgrade", "head"]] + (
    [["-m", "app.seed"]] if Path("app/seed.py").exists() else []
):
    subprocess.run([py, *command], check=True)
if not args.qa:
    subprocess.run([py, "-m", "app.demo_roster"], check=True)
launch(
    "api",
    [
        py,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        str(api),
        "--no-access-log",
    ],
    ".",
)
launch("ui", [node, "node_modules/vite/bin/vite.js", "--port", str(ui)], "frontend")
for _ in range(25):
    time.sleep(1)
    try:
        with urllib.request.urlopen(url + "/api/health/ready", timeout=2) as response:
            if json.load(response)["database"] == "connected":
                print("AssetDesk ready", url)
                sys.exit(0)
    except OSError, ValueError:
        pass
sys.exit(f"Inspect .local/{profile}-api.log and .local/{profile}-ui.log")
