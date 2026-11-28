from extract import count_lines


def test_count_lines_one_record_per_line(tmp_path):
    path = tmp_path / "sample.jsonl"
    path.write_text('{"casenumber": "1"}\n{"casenumber": "2"}\n{"casenumber": "3"}\n', encoding="utf-8")
    assert count_lines(path) == 3


def test_count_lines_without_trailing_newline(tmp_path):
    path = tmp_path / "sample.jsonl"
    path.write_text('{"casenumber": "1"}\n{"casenumber": "2"}', encoding="utf-8")
    assert count_lines(path) == 2


def test_count_lines_empty_file(tmp_path):
    path = tmp_path / "sample.jsonl"
    path.write_text("", encoding="utf-8")
    assert count_lines(path) == 0


def test_count_lines_ignores_blank_lines(tmp_path):
    path = tmp_path / "sample.jsonl"
    path.write_text('{"casenumber": "1"}\n\n{"casenumber": "2"}\n', encoding="utf-8")
    assert count_lines(path) == 2