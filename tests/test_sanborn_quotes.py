"""Every Sanborn statement marked Checked must record the excerpt that was read."""

import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "sources" / "SANBORN_QUOTES.md"


def test_checked_rows_have_excerpts():
    text = DOC.read_text(encoding="utf-8")
    checked = set(re.findall(r"^\| (\d+) \|.*\| Checked \|", text, re.MULTILINE))
    section = text.split("## Primary-source checks", 1)[1].split("## Sources", 1)[0]
    excerpts = set(re.findall(r'^- Row (\d+): ".+"$', section, re.MULTILINE))

    rows = set(re.findall(r"^\| (\d+) \|.*\| (?:Checked|Reported|Quote) \|", text, re.MULTILINE))

    assert checked
    assert checked <= excerpts  # Reported rows may also quote what was read
    assert excerpts <= rows
    assert "https://" in section
    assert re.search(r"\d{4}-\d{2}-\d{2}", section)
