from pathlib import Path


def test_imported_packages_are_listed():
    listed = {
        line.split("==")[0].strip().lower()
        for line in Path("requirements.txt").read_text().splitlines()
    }

    assert {"mcp", "google-genai", "httpx2", "httpx", "pytest"} <= listed
