from __future__ import annotations

import ast
import re
from pathlib import Path

KNOWN_OK = {"requests", "fastapi", "uvicorn", "pydantic", "openai", "pytest", "python-dotenv"}
BAD_FILE = Path(__file__).with_name("bad_requirements.txt")


def _parse_req_names(text: str) -> list[str]:
    names = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name = re.split(r"[<>=!;]", line, maxsplit=1)[0].strip()
        if name:
            names.append(name)
    return names


def test_reject_hallucinated_dependency():
    names = _parse_req_names(BAD_FILE.read_text(encoding="utf-8"))
    unknown = [n for n in names if n not in KNOWN_OK]
    assert unknown, "fixture should contain at least one unknown package"
    # Gate: any unknown name fails the check (CI would block merge)
    assert "not-a-real-pkg-xyz-aiagent-course" in unknown


def test_weak_assert_antipattern_detected():
    """Demonstrate weak assertion smell (always-true)."""
    src = "assert True  # weak"
    tree = ast.parse(src)
    weak = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert) and isinstance(node.test, ast.Constant) and node.test.value is True:
            weak = True
    assert weak is True
