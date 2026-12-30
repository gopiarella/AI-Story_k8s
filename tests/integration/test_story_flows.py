import io
from unittest.mock import Mock

import app as story_app


def test_uploaded_story_context_flows_into_gemini_and_chat(client, monkeypatch):
    response_from_gemini = Mock(status_code=200)
    response_from_gemini.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": (
                                "Response: Continuing your story.\n"
                                "Title: The Next Chapter\n"
                                "Story:\nMira crossed the river."
                            )
                        }
                    ]
                }
            }
        ]
    }
    gemini_request = Mock(return_value=response_from_gemini)
    monkeypatch.setattr(story_app.requests, "post", gemini_request)

    upload_response = client.post(
        "/upload-file",
        data={
            "file": (io.BytesIO(b"The monsoon winds rose."), "source.txt")
        },
        content_type="multipart/form-data",
    )
    uploaded_file = upload_response.get_json()

    chat_response = client.post(
        "/chat-story",
        json={
            "userMessage": "Continue this story",
            "uploadedContent": uploaded_file["content"],
            "fileDetails": uploaded_file["fileDetails"],
        },
    )

    result = chat_response.get_json()
    prompt = gemini_request.call_args.kwargs["json"]["contents"][0]["parts"][0][
        "text"
    ]
    assert upload_response.status_code == 200
    assert chat_response.status_code == 200
    assert result["story"]["title"] == "The Next Chapter"
    assert result["story"]["content"] == "Mira crossed the river."
    assert "The monsoon winds rose." in prompt
    assert "source.txt" in prompt


def test_generated_story_can_be_downloaded(client, monkeypatch):
    response_from_gemini = Mock(status_code=200)
    response_from_gemini.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": (
                                "Response: Story ready.\n"
                                "Title: Monsoon Journey\n"
                                "Story:\nRain opened the old road."
                            )
                        }
                    ]
                }
            }
        ]
    }
    monkeypatch.setattr(
        story_app.requests,
        "post",
        Mock(return_value=response_from_gemini),
    )

    story_response = client.post(
        "/chat-story",
        json={"userMessage": "Create a story about a monsoon journey"},
    )
    story = story_response.get_json()["story"]
    download_response = client.post(
        "/download/txt",
        json={"title": story["title"], "content": story["content"]},
    )

    assert story_response.status_code == 200
    assert download_response.status_code == 200
    assert download_response.data == (
        b"Monsoon Journey\n\nRain opened the old road."
    )
