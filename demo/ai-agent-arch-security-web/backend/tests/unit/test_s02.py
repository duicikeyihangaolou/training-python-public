import asyncio

from app.sections import s02_pattern_map


def test_s02_pattern_map():
    out = asyncio.run(s02_pattern_map.run())
    assert out["section"] == "s02"
    assert len(out["rows"]) >= 5
