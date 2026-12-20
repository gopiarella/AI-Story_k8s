from flask import Flask, render_template, request, jsonify, send_file
import requests
import io
from docx import Document
import tempfile
import os
from werkzeug.utils import secure_filename
from PyPDF2 import PdfReader
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from dotenv import load_dotenv
from pymongo import MongoClient
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------
# Environment configuration
# ---------------------------------------------------------
load_dotenv(Path(__file__).with_name(".env"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "ai_story_generator")
MONGODB_COLLECTION = os.getenv("MONGODB_COLLECTION", "conversations")

if not GEMINI_API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is not set. "
        "Create a .env file containing GEMINI_API_KEY=YOUR_KEY"
    )

app = Flask(__name__)

_mongo_client = None


def save_conversation(question, answer, **metadata):
    """Persist one successful user request and its generated answer."""
    global _mongo_client

    if not MONGODB_URI:
        raise RuntimeError(
            "MONGODB_URI is not set. Add your MongoDB connection string to .env."
        )

    if _mongo_client is None:
        _mongo_client = MongoClient(
            MONGODB_URI,
            serverSelectionTimeoutMS=5000,
        )

    document = {
        "question": question,
        "answer": answer,
        "createdAt": datetime.now(timezone.utc),
    }
    if metadata:
        document["metadata"] = metadata

    _mongo_client[MONGODB_DATABASE][MONGODB_COLLECTION].insert_one(document)

# Gemini REST API configuration
GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/"
    "v1beta/models/gemini-3.5-flash-lite:generateContent"
)


# ---------------------------------------------------------
# Gemini API helper
# ---------------------------------------------------------
def call_gemini_api(prompt):
    """Send a prompt to Gemini and return the generated text."""

    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.8,
            "topP": 0.9,
            "maxOutputTokens": 4000
        }
    }

    url = f"{GEMINI_API_URL}?key={GEMINI_API_KEY}"

    try:
        response = requests.post(
            url,
            headers={
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=60
        )

        print("Gemini HTTP status:", response.status_code)

        if response.status_code != 200:
            raise Exception(
                f"Gemini API error: "
                f"{response.status_code} - {response.text}"
            )

        result = response.json()

        candidates = result.get("candidates", [])

        if not candidates:
            raise Exception(
                f"Gemini returned no candidates: {result}"
            )

        content = candidates[0].get("content", {})
        parts = content.get("parts", [])

        if not parts:
            raise Exception(
                f"Gemini returned no text parts: {result}"
            )

        return parts[0].get("text", "").strip()

    except requests.exceptions.Timeout:
        raise Exception("Gemini API request timed out after 60 seconds.")

    except requests.exceptions.RequestException as e:
        raise Exception(f"Gemini network error: {str(e)}")


# ---------------------------------------------------------
# Home page
# ---------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"})


# ---------------------------------------------------------
# Generate sequel
# ---------------------------------------------------------
@app.route("/generate-story", methods=["POST"])
def generate_story():
    try:
        data = request.get_json(silent=True) or {}

        story_part1 = data.get("storyPart1", "")
        genre = data.get("genre", "Epic Adventure")
        characters = data.get("characters", "")

        num_chapters = int(data.get("numChapters", 1))
        passages_per_chapter = int(data.get("passagesPerChapter", 1))
        words_per_passage = int(data.get("wordsPerPassage", 500))
        total_word_count = (
            num_chapters
            * passages_per_chapter
            * words_per_passage
        )

        prompt = f"""You are a cinematic story sequel generator.

Here is the original story (Part 1):
{story_part1}

Genre: {genre}
Main characters: {characters}

Story Structure Requirements:
- Number of chapters: {num_chapters}
- Passages per chapter: {passages_per_chapter}
- Words per passage: approximately {words_per_passage}
- Total word count: approximately {total_word_count} words

Instructions:
- Write a direct sequel following the exact structure above.
- Each chapter should be clearly marked (Chapter 1, Chapter 2, etc.).
- Each passage within a chapter should flow naturally into the next.
- Use Indian names and cultural elements where possible.
- Give a strong, cinematic title using Indian themes or names.
- Show characters in action, reflecting cinematic roles
  such as hero, villain, mentor, and sidekick.
- Make the tone, pacing, and world consistent with the original.
- Make it engaging and complete within the requested word limit.
- Format the story with clear chapter breaks and passage divisions.

Output format:
Title: [Auto-generated title]
Story: [Generated sequel with proper chapter and passage structure]
"""

        generated_text = call_gemini_api(prompt)

        lines = generated_text.splitlines()

        title = "Epic Sequel"
        story_content = generated_text

        for i, line in enumerate(lines):
            if line.strip().lower().startswith("title:"):
                title = line.split(":", 1)[1].strip()

                remaining_lines = lines[i + 1:]

                if remaining_lines and remaining_lines[0].strip().lower().startswith("story:"):
                    remaining_lines = remaining_lines[1:]

                story_content = "\n".join(remaining_lines).strip()
                break

        save_conversation(
            story_part1,
            {"title": title, "content": story_content},
            type="sequel",
            genre=genre,
            characters=characters,
        )

        return jsonify({
            "success": True,
            "story": {
                "title": title,
                "content": story_content,
                "wordCount": total_word_count,
                "genre": genre,
                "characters": characters,
                "structure": {
                    "chapters": num_chapters,
                    "passagesPerChapter": passages_per_chapter,
                    "wordsPerPassage": words_per_passage
                }
            }
        })

    except Exception as e:
        import traceback

        print("\n========== GENERATE STORY ERROR ==========")
        print("ERROR:", str(e))
        traceback.print_exc()
        print("==========================================\n")

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# ---------------------------------------------------------
# Download story
# ---------------------------------------------------------
@app.route("/download/<format_type>", methods=["POST"])
def download_story(format_type):
    try:
        data = request.get_json(silent=True) or {}

        title = data.get("title", "Story")
        content = data.get("content", "")

        # Keep filenames safe
        safe_title = secure_filename(title) or "Story"

        if format_type == "txt":
            text = f"{title}\n\n{content}"

            txt_bytes = io.BytesIO(
                text.encode("utf-8")
            )
            txt_bytes.seek(0)

            return send_file(
                txt_bytes,
                as_attachment=True,
                download_name=f"{safe_title}.txt",
                mimetype="text/plain"
            )

        elif format_type == "pdf":
            buffer = io.BytesIO()

            doc = SimpleDocTemplate(
                buffer,
                pagesize=letter
            )

            styles = getSampleStyleSheet()

            title_style = ParagraphStyle(
                "CustomTitle",
                parent=styles["Heading1"],
                fontSize=24,
                spaceAfter=30,
                alignment=1
            )

            story_elements = [
                Paragraph(title, title_style),
                Spacer(1, 12)
            ]

            paragraphs = content.split("\n\n")

            for para in paragraphs:
                if para.strip():
                    story_elements.append(
                        Paragraph(
                            para.strip().replace("&", "&amp;"),
                            styles["Normal"]
                        )
                    )
                    story_elements.append(
                        Spacer(1, 12)
                    )

            doc.build(story_elements)
            buffer.seek(0)

            return send_file(
                buffer,
                as_attachment=True,
                download_name=f"{safe_title}.pdf",
                mimetype="application/pdf"
            )

        elif format_type == "docx":
            doc = Document()

            title_para = doc.add_heading(title, 0)
            title_para.alignment = 1

            doc.add_paragraph()

            paragraphs = content.split("\n\n")

            for para in paragraphs:
                if para.strip():
                    doc.add_paragraph(para.strip())

            buffer = io.BytesIO()
            doc.save(buffer)
            buffer.seek(0)

            return send_file(
                buffer,
                as_attachment=True,
                download_name=f"{safe_title}.docx",
                mimetype=(
                    "application/vnd.openxmlformats-officedocument."
                    "wordprocessingml.document"
                )
            )

        return jsonify({
            "success": False,
            "error": "Invalid format"
        }), 400

    except Exception as e:
        import traceback

        print("\n========== DOWNLOAD ERROR ==========")
        print("ERROR:", str(e))
        traceback.print_exc()
        print("====================================\n")

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# ---------------------------------------------------------
# AI Story Chat
# ---------------------------------------------------------
@app.route("/chat-story", methods=["POST"])
def chat_story():
    try:
        data = request.get_json(silent=True) or {}

        user_message = data.get("userMessage", "").strip()

        if not user_message:
            return jsonify({
                "success": False,
                "error": "User message is required"
            }), 400

        genre = data.get("genre", "Epic Adventure")
        characters = data.get("characters", "")

        num_chapters = int(
            data.get("numChapters", 1)
        )

        passages_per_chapter = int(
            data.get("passagesPerChapter", 1)
        )

        words_per_passage = int(
            data.get("wordsPerPassage", 500)
        )

        uploaded_content = data.get(
            "uploadedContent"
        )

        file_details = data.get(
            "fileDetails"
        )

        total_word_count = (
            num_chapters
            * passages_per_chapter
            * words_per_passage
        )

        # Determine whether the user wants a story
        story_keywords = [
            "generate",
            "create",
            "write",
            "sequel",
            "continue",
            "story",
            "chapter"
        ]

        should_generate_story = any(
            keyword in user_message.lower()
            for keyword in story_keywords
        )

        if should_generate_story:

            context = (
                f"User request: {user_message}\n"
            )

            if uploaded_content:
                context += (
                    "\nUploaded file content:\n"
                    f"{uploaded_content}\n"
                )

            if file_details:
                context += (
                    f"\nUploaded file details: "
                    f"{file_details}\n"
                )

            prompt = f"""You are a creative AI story assistant.

{context}

Genre: {genre}
Characters: {characters}

Story Structure:
- Chapters: {num_chapters}
- Passages per chapter: {passages_per_chapter}
- Words per passage: approximately {words_per_passage}
- Total target length: approximately {total_word_count} words

Based on the user's request, create an appropriate story.

If uploaded content is provided, use it as context or
source material. Do not invent facts about uploaded
material that are not present in it.

Instructions:
- Respond to the user's specific request.
- Use Indian names and cultural elements where appropriate.
- Give a strong cinematic title.
- Make the story engaging and complete.
- Show characters in action.
- Follow the requested structure and approximate word count.

Output format:
Response: [Brief response acknowledging the request]
Title: [Auto-generated title]
Story: [Generated story content]
"""

            generated_text = call_gemini_api(prompt)

            lines = generated_text.splitlines()

            response_text = "I've generated your story!"
            title = "Epic Story"
            story_content = generated_text

            title_index = None

            for i, line in enumerate(lines):
                stripped = line.strip()

                if stripped.lower().startswith("response:"):
                    response_text = (
                        stripped.split(":", 1)[1].strip()
                    )

                elif stripped.lower().startswith("title:"):
                    title = (
                        stripped.split(":", 1)[1].strip()
                    )
                    title_index = i
                    break

            if title_index is not None:
                story_lines = lines[title_index + 1:]

                if (
                    story_lines
                    and story_lines[0].strip().lower().startswith("story:")
                ):
                    story_lines = story_lines[1:]

                story_content = "\n".join(
                    story_lines
                ).strip()

            save_conversation(
                user_message,
                {"response": response_text, "story": {
                    "title": title,
                    "content": story_content,
                }},
                type="story_generation",
                genre=genre,
                characters=characters,
            )

            return jsonify({
                "success": True,
                "response": response_text,
                "story": {
                    "title": title,
                    "content": story_content,
                    "wordCount": total_word_count,
                    "genre": genre,
                    "characters": characters
                }
            })

        # Normal conversational response
        else:

            prompt = f"""You are a helpful AI story assistant.

The user said:
"{user_message}"

Respond helpfully and conversationally.

If they are asking about stories, file uploads,
writing, plot development, characters, or storytelling,
provide useful guidance.

Keep the response concise and friendly.
"""

            response = call_gemini_api(prompt)

            save_conversation(
                user_message,
                response,
                type="chat",
            )

            return jsonify({
                "success": True,
                "response": response
            })

    except Exception as e:
        import traceback

        print("\n========== CHAT STORY ERROR ==========")
        print("ERROR:", str(e))
        traceback.print_exc()
        print("======================================\n")

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# ---------------------------------------------------------
# Upload TXT / PDF / DOCX
# ---------------------------------------------------------
@app.route("/upload-file", methods=["POST"])
def upload_file():
    try:
        if "file" not in request.files:
            return jsonify({
                "success": False,
                "error": "No file provided"
            }), 400

        uploaded_file = request.files["file"]

        if not uploaded_file or not uploaded_file.filename:
            return jsonify({
                "success": False,
                "error": "No file selected"
            }), 400

        filename = secure_filename(
            uploaded_file.filename
        )

        ext = (
            filename.rsplit(".", 1)[1].lower()
            if "." in filename
            else ""
        )

        text_content = ""

        if ext == "txt":

            text_content = uploaded_file.read().decode(
                "utf-8",
                errors="replace"
            )

        elif ext == "pdf":

            reader = PdfReader(uploaded_file)

            text_content = "\n".join(
                page.extract_text() or ""
                for page in reader.pages
            )

        elif ext == "docx":

            temp_path = os.path.join(
                tempfile.gettempdir(),
                filename
            )

            uploaded_file.save(temp_path)

            try:
                doc = Document(temp_path)

                text_content = "\n".join(
                    p.text
                    for p in doc.paragraphs
                )
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)

        else:
            return jsonify({
                "success": False,
                "error": (
                    "Unsupported file type. "
                    "Use TXT, PDF, or DOCX."
                )
            }), 400

        return jsonify({
            "success": True,
            "content": text_content.strip(),
            "fileDetails": {
                "name": filename,
                "type": ext
            }
        })

    except Exception as e:
        import traceback

        print("\n========== UPLOAD ERROR ==========")
        print("ERROR:", str(e))
        traceback.print_exc()
        print("==================================\n")

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# ---------------------------------------------------------
# Run application
# ---------------------------------------------------------
if __name__ == "__main__":
    app.config["PROPAGATE_EXCEPTIONS"] = True
    app.config["DEBUG"] = True

    app.run(
        debug=True,
        host="0.0.0.0",
        port=8080
    )
