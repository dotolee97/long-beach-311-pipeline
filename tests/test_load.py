import pytest

import load


def test_latest_raw_file_picks_newest_date(tmp_path, monkeypatch):
    for name in [
        "service_requests_2026-11-23.jsonl",
        "service_requests_2026-11-28.jsonl",
        "service_requests_2026-10-30.jsonl",
    ]:
        (tmp_path / name).write_text("", encoding="utf-8")
    monkeypatch.setattr(load, "RAW_DIR", tmp_path)

    assert load.latest_raw_file().name == "service_requests_2026-11-28.jsonl"


def test_latest_raw_file_errors_when_folder_is_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(load, "RAW_DIR", tmp_path)

    with pytest.raises(FileNotFoundError):
        load.latest_raw_file()