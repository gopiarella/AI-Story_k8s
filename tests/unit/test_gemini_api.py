from unittest.mock import Mock

import pytest
import requests

import app as story_app


def test_returns_trimmed_generated_text(monkeypatch):
    response = Mock()
    response.status_code = 200
    response.json.return_value = {
        "candidates": [
            {"content": {"parts": [{"text": "  A generated story. \n"}]}}
        ]
    }
    post = Mock(return_value=response)
    monkeypatch.setattr(story_app.requests, "post", post)

    result = story_app.call_gemini_api("Write a story")

    assert result == "A generated story."
    assert "key=test-gemini-api-key" in post.call_args.args[0]
    assert post.call_args.kwargs["json"]["contents"][0]["parts"][0]["text"] == (
        "Write a story"
    )
    assert post.call_args.kwargs["timeout"] == 60


def test_raises_for_non_200_response(monkeypatch):
    monkeypatch.setattr(
        story_app.requests,
        "post",
        Mock(return_value=Mock(status_code=503, text="service unavailable")),
    )

    with pytest.raises(Exception, match="503 - service unavailable"):
        story_app.call_gemini_api("Write a story")


def test_raises_when_response_has_no_candidates(monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = {"candidates": []}
    monkeypatch.setattr(story_app.requests, "post", Mock(return_value=response))

    with pytest.raises(Exception, match="no candidates"):
        story_app.call_gemini_api("Write a story")


def test_raises_when_candidate_has_no_text_parts(monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = {"candidates": [{"content": {"parts": []}}]}
    monkeypatch.setattr(story_app.requests, "post", Mock(return_value=response))

    with pytest.raises(Exception, match="no text parts"):
        story_app.call_gemini_api("Write a story")


def test_converts_timeout_to_clear_error(monkeypatch):
    monkeypatch.setattr(
        story_app.requests,
        "post",
        Mock(side_effect=requests.exceptions.Timeout),
    )

    with pytest.raises(Exception, match="timed out after 60 seconds"):
        story_app.call_gemini_api("Write a story")


def test_converts_network_error_to_clear_error(monkeypatch):
    monkeypatch.setattr(
        story_app.requests,
        "post",
        Mock(side_effect=requests.exceptions.ConnectionError("offline")),
    )

    with pytest.raises(Exception, match="Gemini network error: offline"):
        story_app.call_gemini_api("Write a story")
