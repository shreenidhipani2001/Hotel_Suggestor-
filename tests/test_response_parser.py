import json
from pathlib import Path

import pytest

from app.services.response_parser import ResponseParser

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def parser() -> ResponseParser:
    return ResponseParser()


def test_parse_valid_json(parser: ResponseParser):
    raw = (FIXTURES / "llm_response_valid.json").read_text(encoding="utf-8")
    result = parser.parse(raw)
    assert result is not None
    assert result.summary is not None
    assert len(result.recommendations) == 2
    assert result.recommendations[0].restaurant_id == "r1"
    assert result.recommendations[0].rank == 1


def test_parse_fenced_json(parser: ResponseParser):
    inner = '{"summary": "ok", "recommendations": [{"restaurant_id": "x", "rank": 1, "explanation": "nice"}]}'
    raw = f"Here is the result:\n```json\n{inner}\n```"
    result = parser.parse(raw)
    assert result is not None
    assert result.recommendations[0].restaurant_id == "x"


def test_parse_invalid_returns_none(parser: ResponseParser):
    raw = (FIXTURES / "llm_response_invalid.json").read_text(encoding="utf-8")
    assert parser.parse(raw) is None


def test_parse_empty_recommendations(parser: ResponseParser):
    raw = json.dumps({"summary": "none", "recommendations": []})
    result = parser.parse(raw)
    assert result is not None
    assert result.recommendations == []


def test_parse_drops_items_without_id(parser: ResponseParser):
    raw = json.dumps(
        {
            "recommendations": [
                {"rank": 1, "explanation": "no id"},
                {"restaurant_id": "ok", "rank": 2, "explanation": "yes"},
            ]
        }
    )
    result = parser.parse(raw)
    assert result is not None
    assert len(result.recommendations) == 1
    assert result.recommendations[0].restaurant_id == "ok"
