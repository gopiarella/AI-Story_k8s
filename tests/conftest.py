import os

import pytest

os.environ["GEMINI_API_KEY"] = "test-gemini-api-key"

import app as story_app


@pytest.fixture
def client():
    story_app.app.config.update(TESTING=True)
    with story_app.app.test_client() as test_client:
        yield test_client
