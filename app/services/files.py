"""Offline, UTF-8 synthetic data validation. No account or permission writes."""

import csv
import os
from datetime import date
from pathlib import Path
from uuid import uuid4

from email_validator import EmailNotValidError, validate_email

from app.utils.errors import FileProcessingError

FORMATS = {
    "employees.txt": ["code", "name", "email"],
    "assets.txt": ["tag", "type", "brand", "model", "serial", "purchase_date"],
    "tickets.txt": ["code", "reporter", "title", "description"],
}


def validate(filename, values):
    if len(values) != len(FORMATS[filename]):
        return "wrong field count"
    if not all(values):
        return "missing required field"
    if filename == "employees.txt":
        try:
            validate_email(values[2], check_deliverability=False)
        except EmailNotValidError:
            return "invalid email"
    if filename == "assets.txt":
        if values[1] not in ("Laptop", "Desktop", "Monitor", "Keyboard", "Mouse", "Printer", "Other"):
            return "invalid type"
        try:
            date.fromisoformat(values[-1])
        except ValueError:
            return "invalid purchase date"
    return None


def process(root):
    root = Path(root).resolve()
    run = root / "results" / uuid4().hex
    archive = root / "archive"
    for folder in (root / "results", archive, root / "runs.log"):
        if folder.is_symlink() or not folder.resolve().is_relative_to(root):
            raise FileProcessingError("Unsafe destination")
    try:
        names = sorted(set(os.listdir(root)).intersection(FORMATS))
        if not names:
            raise FileProcessingError("No recognized input files")
        os.makedirs(run)
        os.makedirs(archive, exist_ok=True)
        totals = {}
        for name in names:
            src = root / name
            if not os.path.isfile(src) or src.is_symlink() or src.resolve().parent != root:
                raise FileProcessingError("Unsafe source")
            count = dict(lines=0, words=0, characters=0, accepted=0, rejected=0)
            seen = set()
            with (
                src.open(encoding="utf-8-sig") as source,
                (run / name).open("x", encoding="utf8", newline="") as good,
                (run / ("rejected-" + name)).open("x", encoding="utf8", newline="") as bad,
            ):
                for n, line in enumerate(source, 1):
                    count["lines"] += 1
                    count["words"] += len(line.split())
                    count["characters"] += len(line)
                    try:
                        row = [
                            field.strip() for field in next(csv.reader([line], strict=True))
                        ]
                    except csv.Error:
                        reason = "invalid CSV"
                    else:
                        reason = validate(name, row)
                        if not reason and row[0].upper() in seen:
                            reason = "duplicate key"
                    if reason:
                        count["rejected"] += 1
                        csv.writer(bad).writerow([n, reason])
                    else:
                        seen.add(row[0].upper())
                        count["accepted"] += 1
                        csv.writer(good).writerow(row)
            totals[name] = count
            with (root / "runs.log").open("a", encoding="utf8") as out:
                out.write(f"{run.name} {name} {count}\n")
            os.rename(src, archive / (run.name + "-" + name))
    except (OSError, UnicodeError) as exc:
        raise FileProcessingError(
            "File processing failed. Check input, permissions and archive."
        ) from exc
    return totals


if __name__ == "__main__":
    import sys

    try:
        print(process(sys.argv[1] if len(sys.argv) > 1 else "data/runs"))
    except FileProcessingError as exc:
        sys.exit(str(exc))
