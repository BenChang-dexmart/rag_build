"""Regression tests for cross-page table transcription."""
import importlib.util
import json
from pathlib import Path


def test_continuation_pages(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[2] / "corpus_v3"
    monkeypatch.syspath_prepend(str(root))
    spec = importlib.util.spec_from_file_location("build3", root / "build.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    monkeypatch.setattr(build, "HERE", tmp_path)
    src = tmp_path / "src" / "fixture.md"
    src.parent.mkdir()
    header = "| ID | Field | EEP | RAM | Description | Default | Eff | Mode |\n" + "|---" * 8 + "|\n"
    src.write_text("<!-- page 1 -->\n" + header +
                   "| 10-11 | Range | A | B | from | 3 | D | P |\n\n<!-- page 2 -->\n" + header +
                   "| 10-11 | Range | A | B | here | | | |\n"
                   "| 10-12 | Next | A | B | separate | | | |\n")
    build.build(src)
    lines = (tmp_path / src.name).read_text().splitlines()
    assert lines[2] == "| 10-11 | Range | A | B | from<br>here | 3 | D | P |"
    assert lines[-1].startswith("| 10-12")
    assert len(lines) == 7
    runs = json.loads((tmp_path / "fixture.md.pagemap.json").read_text())["runs"]
    assert runs == [[1, 1, 1], [3, 1, 2], [4, 1, 1], [5, 2, 2]]
