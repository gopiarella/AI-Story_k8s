import io

import app as story_app


def test_health_endpoint(client):
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_generate_story_formats_generated_title_and_structure(client, monkeypatch):
    generate = lambda prompt: (
        "Title: The River's Promise\nStory:\nA new journey begins."
    )
    monkeypatch.setattr(story_app, "call_gemini_api", generate)

    response = client.post(
        "/generate-story",
        json={
            "storyPart1": "The original tale",
            "genre": "Fantasy",
            "characters": "Mira",
            "numChapters": 2,
            "passagesPerChapter": 3,
            "wordsPerPassage": 100,
        },
    )

    result = response.get_json()
    assert response.status_code == 200
    assert result["success"]
    assert result["story"]["title"] == "The River's Promise"
    assert result["story"]["content"] == "A new journey begins."
    assert result["story"]["wordCount"] == 600
    assert result["story"]["structure"] == {
        "chapters": 2,
        "passagesPerChapter": 3,
        "wordsPerPassage": 100,
    }


def test_generate_story_defaults_optional_fields(client, monkeypatch):
    monkeypatch.setattr(story_app, "call_gemini_api", lambda prompt: "A tale")

    response = client.post("/generate-story", json={})

    result = response.get_json()
    assert response.status_code == 200
    assert result["story"]["wordCount"] == 500
    assert result["story"]["genre"] == "Epic Adventure"


def test_generate_story_rejects_non_numeric_structure(client):
    response = client.post("/generate-story", json={"numChapters": "many"})

    assert response.status_code == 500
    assert not response.get_json()["success"]
    assert "invalid literal" in response.get_json()["error"]


def test_chat_rejects_missing_or_blank_message(client):
    for payload in ({}, {"userMessage": "   "}):
        response = client.post("/chat-story", json=payload)

        assert response.status_code == 400
        assert response.get_json()["error"] == "User message is required"


def test_chat_returns_conversational_response_without_story(client, monkeypatch):
    monkeypatch.setattr(
        story_app,
        "call_gemini_api",
        lambda prompt: "Try giving your hero a difficult choice.",
    )

    response = client.post(
        "/chat-story",
        json={"userMessage": "How do I build a character?"},
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "success": True,
        "response": "Try giving your hero a difficult choice.",
    }


def test_chat_generates_story_for_story_request(client, monkeypatch):
    monkeypatch.setattr(
        story_app,
        "call_gemini_api",
        lambda prompt: (
            "Response: Here is your story.\nTitle: Monsoon\nStory:\nRain fell."
        ),
    )

    response = client.post(
        "/chat-story",
        json={
            "userMessage": "Write a story",
            "numChapters": 2,
            "passagesPerChapter": 1,
            "wordsPerPassage": 50,
        },
    )

    result = response.get_json()
    assert response.status_code == 200
    assert result["response"] == "Here is your story."
    assert result["story"]["title"] == "Monsoon"
    assert result["story"]["content"] == "Rain fell."
    assert result["story"]["wordCount"] == 100


def test_downloads_supported_formats(client):
    formats = (
        (
            "txt",
            "text/plain",
            "A_Safe_Title.txt",
            b"A Safe Title\n\nOnce upon a time.",
        ),
        ("pdf", "application/pdf", "A_Safe_Title.pdf", b"%PDF"),
        (
            "docx",
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document",
            "A_Safe_Title.docx",
            b"PK",
        ),
    )

    for format_type, mimetype, filename, signature in formats:
        response = client.post(
            f"/download/{format_type}",
            json={"title": "A Safe Title", "content": "Once upon a time."},
        )

        assert response.status_code == 200
        assert response.mimetype == mimetype
        assert filename in response.headers["Content-Disposition"]
        assert response.data.startswith(signature)


def test_download_rejects_unknown_format(client):
    response = client.post("/download/html", json={})

    assert response.status_code == 400
    assert response.get_json() == {
        "success": False,
        "error": "Invalid format",
    }


def test_upload_rejects_missing_and_unsupported_files(client):
    missing = client.post("/upload-file", data={})
    unsupported = client.post(
        "/upload-file",
        data={"file": (io.BytesIO(b"data"), "story.csv")},
        content_type="multipart/form-data",
    )

    assert missing.status_code == 400
    assert missing.get_json()["error"] == "No file provided"
    assert unsupported.status_code == 400
    assert "Unsupported file type" in unsupported.get_json()["error"]


def test_uploads_txt_docx_and_pdf(client):
    docx_content = io.BytesIO()
    document = story_app.Document()
    document.add_paragraph("DOCX story")
    document.save(docx_content)

    pdf_content = io.BytesIO()
    story_app.SimpleDocTemplate(pdf_content).build(
        [
            story_app.Paragraph(
                "PDF story",
                story_app.getSampleStyleSheet()["Normal"],
            )
        ]
    )

    files = (
        ("story.txt", b"  TXT story  ", "TXT story", "txt"),
        ("story.docx", docx_content.getvalue(), "DOCX story", "docx"),
        ("story.pdf", pdf_content.getvalue(), "PDF story", "pdf"),
    )

    for filename, content, expected_text, expected_type in files:
        response = client.post(
            "/upload-file",
            data={"file": (io.BytesIO(content), filename)},
            content_type="multipart/form-data",
        )

        assert response.status_code == 200
        assert response.get_json()["success"]
        assert expected_text in response.get_json()["content"]
        assert response.get_json()["fileDetails"]["type"] == expected_type
