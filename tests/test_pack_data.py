"""
tests/test_pack_data.py

scripts/pack_data.py puts only the allowed files in the public data package.
"""

import sqlite3
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import pytest

import pack_data

PRIVATE_OR_LICENSED = [
    "logs/requests.jsonl", "logs/errors.log", "sessions/a.json", "knesset_api_cache.sqlite",
    "backups/knesset.db", "knesset.db.bak", "candidates/26/raw_pages.json", "candidates/26/build.log",
    "candidates/26/photos/1.jpg", "candidates/26/logos/1.png", "candidates/26/ballots/1.png",
    "candidates/26/logs/lists.json", "knesset_roster/26/photos/1.jpg", "knesset_roster/26/logos/1.png",
    "knesset_roster/old/roster.json", "mk_photos/1.jpg",
    "raw_transcriptions/25/ועדה/not_meetings/1.json", "raw_transcriptions/25/ועדה/1.doc", "raw_transcriptions/25/1.json",
]

TRANSCRIPT = "raw_transcriptions/25/ועדת_הכספים/05_02_2023_1.json"


def make_database(path: Path, meetings: int = 1) -> None:
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE meetings (meeting_id TEXT, transcript_path TEXT, summary_path TEXT)")
    connection.executemany("INSERT INTO meetings VALUES (?, ?, ?)", [
        (str(i), f"/srv/secret-home/Data/raw_transcriptions/25/a/{i}.json", None) for i in range(meetings)])
    connection.commit()
    connection.close()


@pytest.fixture
def data_dir(tmp_path):
    data = tmp_path / "Data"
    for name in [*PRIVATE_OR_LICENSED, "knesset_roster/26/roster.json", "candidates/26/lists.json", TRANSCRIPT]:
        path = data / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}", encoding="utf-8")
    make_database(data / "knesset.db")
    return data


def test_only_allowed_files_are_packed(data_dir, tmp_path):
    output = tmp_path / "package.zip"
    pack_data.pack(data_dir, output)
    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None
        assert sorted(archive.namelist()) == [
            "Data/candidates/26/lists.json", "Data/knesset.db", "Data/knesset_roster/26/roster.json",
            f"Data/{TRANSCRIPT}"]


@pytest.mark.parametrize("name", PRIVATE_OR_LICENSED)
def test_private_and_licensed_files_are_not_packable(name):
    assert not pack_data.is_packable(name)


def test_empty_database_is_refused(data_dir, tmp_path):
    (data_dir / "knesset.db").unlink()
    make_database(data_dir / "knesset.db", meetings=0)
    with pytest.raises(SystemExit, match="no meetings"):
        pack_data.pack(data_dir, tmp_path / "package.zip")


def test_machine_paths_are_not_in_the_packed_database(data_dir, tmp_path):
    source_bytes = (data_dir / "knesset.db").read_bytes()
    output = tmp_path / "package.zip"
    pack_data.pack(data_dir, output)
    with zipfile.ZipFile(output) as archive:
        packed = Path(archive.extract("Data/knesset.db", tmp_path / "unpacked"))
    connection = sqlite3.connect(packed)
    rows = connection.execute("SELECT * FROM meetings").fetchall()
    connection.close()
    assert rows == [("0", "Data/raw_transcriptions/25/a/0.json", None)]
    assert b"secret-home" in source_bytes
    assert b"secret-home" not in packed.read_bytes()
    assert (data_dir / "knesset.db").read_bytes() == source_bytes
    assert sorted(path.name for path in tmp_path.iterdir()) == ["Data", "package.zip", "unpacked"]


def test_windows_path_becomes_relative():
    assert pack_data.relative_to_data(r"C:\Users\me\Data\summaries\25\x.json") == "Data/summaries/25/x.json"


def test_existing_output_is_not_overwritten(data_dir, tmp_path):
    output = tmp_path / "package.zip"
    output.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        pack_data.pack(data_dir, output)
    assert output.read_bytes() == b"keep"
