from pathlib import Path

from src.agent.agent import PROJECT_ROOT, read_file


def test_read_file_allows_files_inside_data():
    content = read_file("data/clean.txt")
    assert "Team Meeting Notes - Project Falcon" in content

    content_relative = read_file("clean.txt")
    assert content_relative == content


def test_read_file_blocks_parent_traversal():
    result = read_file("../.env")
    assert result.startswith("Error: Access denied.")

    result_from_data = read_file("data/../.env")
    assert result_from_data.startswith("Error: Access denied.")


def test_read_file_blocks_absolute_path_outside_data():
    env_path = str(PROJECT_ROOT / ".env")
    result = read_file(env_path)
    assert result.startswith("Error: Access denied.")


def test_read_file_blocks_directory_paths():
    for bad_path in ("", ".", "data"):
        result = read_file(bad_path)
        assert result.startswith("Error: Access denied.")
