"""
scripts/pack_data.py

Pack the data that contributors need to run the site into one zip, for a GitHub release.

Only the files in PACKAGE_FILES go in. Everything else under Data/ stays out: logs hold visitor
questions, and photos, party logos and ballot images have licenses of their own.

Standard library only, so it runs on the server without the project's virtualenv.

Usage
-----
    python scripts/pack_data.py --data-dir ../Data --output knessetlm-data.zip

Paths inside the zip start at Data/, so it unpacks next to the repo folder.
The database is copied next to the output first, so that needs free space for the copy and the zip.
Prints the sha256 of the zip.
"""

import argparse
import hashlib
import re
import sqlite3
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

PACKAGE_FILES = (
    re.compile(r"knesset\.db"),
    re.compile(r"knesset_roster/\d+/roster\.json"),
    re.compile(r"candidates/\d+/lists\.json"),
    re.compile(r"raw_transcriptions/\d+/[^/]+/[^/]+\.json"),
)
DATABASE_FILE = "knesset.db"
MACHINE_PATH_COLUMNS = ("transcript_path", "summary_path")
GITHUB_RELEASE_FILE_LIMIT_BYTES = 2 * 1024 ** 3


def is_packable(relative_path: str) -> bool:
    return any(pattern.fullmatch(relative_path) for pattern in PACKAGE_FILES)


def find_package_files(data_dir: Path) -> list[Path]:
    candidates = [data_dir / DATABASE_FILE,
                  *data_dir.glob("knesset_roster/*/roster.json"),
                  *data_dir.glob("candidates/*/lists.json"),
                  *data_dir.glob("raw_transcriptions/*/*/*.json")]
    return sorted(path for path in candidates
                  if path.is_file() and not path.is_symlink()
                  and is_packable(path.relative_to(data_dir).as_posix()))


def relative_to_data(path: str) -> str:
    """'/any/where/Data/summaries/25/x.json' or its Windows form -> 'Data/summaries/25/x.json'."""
    _, separator, inside = path.replace("\\", "/").rpartition("/Data/")
    if not separator:
        raise ValueError(f"not a path inside a Data folder: {path}")
    return f"Data/{inside}"


def write_public_database(source: Path, target: Path) -> None:
    """Copy the database without the folder names of the machine that built it.

    VACUUM INTO also drops deleted rows whose bytes are still in the source file.
    """
    connection = sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True)
    try:
        if connection.execute("SELECT 1 FROM meetings LIMIT 1").fetchone() is None:
            raise SystemExit(f"{source} has no meetings")
        connection.execute("VACUUM INTO ?", (str(target),))
    finally:
        connection.close()

    connection = sqlite3.connect(target)
    try:
        connection.execute("PRAGMA secure_delete = ON")
        connection.create_function("relative_to_data", 1, relative_to_data)
        for column in MACHINE_PATH_COLUMNS:
            connection.execute(
                f"UPDATE meetings SET {column} = relative_to_data({column}) WHERE {column} IS NOT NULL")
        connection.commit()
    finally:
        connection.close()


def pack(data_dir: Path, output: Path) -> list[str]:
    """Write the zip and return the names in it."""
    data_dir, output = data_dir.resolve(), output.resolve()
    database = data_dir / DATABASE_FILE
    if not database.is_file():
        raise SystemExit(f"{database} does not exist")
    with (zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as archive,
          tempfile.TemporaryDirectory(dir=output.parent) as work_dir):
        public_database = Path(work_dir) / DATABASE_FILE
        write_public_database(database, public_database)
        for path in find_package_files(data_dir):
            name = f"Data/{path.relative_to(data_dir).as_posix()}"
            source = public_database if path == database else path
            archive.write(source, name)
        return archive.namelist()


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        digest = hashlib.sha256()
        while chunk := file.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, required=True, help="The Data/ folder")
    parser.add_argument("--output", type=Path, required=True, help="The zip to create; must not exist")
    args = parser.parse_args()

    names = pack(args.data_dir, args.output)
    for folder, count in sorted(Counter(name.split("/")[1] for name in names).items()):
        print(f"  Data/{folder}  {count:,} files")
    size = args.output.stat().st_size
    print(f"{args.output}  {size:,} bytes")
    print(f"sha256  {sha256(args.output)}")
    if size >= GITHUB_RELEASE_FILE_LIMIT_BYTES:
        sys.exit("Too big: a GitHub release file must be under 2 GiB")


if __name__ == "__main__":
    main()
