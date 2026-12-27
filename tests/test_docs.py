from pathlib import Path

ROOT = Path(__file__).parent.parent
MAX_LINES = 150


def test_every_doc_is_at_most_150_lines():
    docs = [p for p in ROOT.rglob("*.md") if not {".venv", ".git"} & set(p.parts)]
    too_long = {
        str(p.relative_to(ROOT)): n
        for p in docs
        if (n := len(p.read_text().splitlines())) > MAX_LINES
    }
    assert docs and not too_long, f"split these docs: {too_long}"
