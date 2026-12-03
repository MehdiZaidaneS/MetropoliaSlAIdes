import re
import uuid
from flask import session
import os

from dotenv import load_dotenv
from flask import Flask, render_template, request

from services.pdf_service import extract_text_from_pdf
from services.ai_service import generate_quiz

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

quiz_sessions = {}

def normalize_answer(answer):
    answer = answer.lower().strip()
    answer = re.sub(r"[^\w\s]", "", answer)
    answer = re.sub(r"\s+", " ", answer)

    return answer

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    uploaded_file = request.files.get("file")

    if not uploaded_file or uploaded_file.filename == "":
        return render_template(
            "index.html",
            error="Please select a PDF file."
        )

    if not uploaded_file.filename.lower().endswith(".pdf"):
        return render_template(
            "index.html",
            error="Only PDF files are supported."
        )

    try:
        pdf_bytes = uploaded_file.read()

        if not pdf_bytes.startswith(b"%PDF-"):
            raise ValueError("The uploaded file is not a valid PDF.")

        pages = extract_text_from_pdf(pdf_bytes)

        num_questions = int(request.form.get("num_questions", 10))
        difficulty = request.form.get("difficulty", "medium")

        quiz = generate_quiz(
            pages=pages,
            num_questions=num_questions,
            difficulty=difficulty
        )

        # Convert the Pydantic response into a Python dictionary.
        quiz = quiz.model_dump()

        # Create a unique ID for this quiz.
        quiz_id = str(uuid.uuid4())

        quiz_sessions[quiz_id] = {
            "quiz": quiz,
            "filename": uploaded_file.filename,
            "result": None
        }

        session["quiz_id"] = quiz_id

        return render_template(
            "quiz.html",
            quiz=quiz,
            filename=uploaded_file.filename
        )

    except ValueError as error:
        return render_template("index.html", error=str(error))

    except Exception:
        app.logger.exception("Quiz generation failed")

        return render_template(
            "index.html",
            error="Something went wrong while generating your quiz. Please try again."
        )

@app.route("/submit", methods=["POST"])
def submit_quiz():

    quiz_id = session.get("quiz_id")

    if not quiz_id or quiz_id not in quiz_sessions:
        return "Quiz not found. Please upload your PDF again.", 404

    quiz = quiz_sessions[quiz_id]["quiz"]

    score = 0
    results = []

    for index, question in enumerate(quiz["questions"]):

        user_answer = request.form.get(f"question_{index}", "").strip()

        correct_answer = question["correct_answer"]

        # Compare answers.
        is_correct = (
            normalize_answer(user_answer)
            == normalize_answer(correct_answer)
            and user_answer != ""
        )

        if is_correct:
            score += 1

        results.append({
            "question": question["question"],
            "user_answer": user_answer or "Not answered",
            "correct_answer": correct_answer,
            "is_correct": is_correct,
            "explanation": question["explanation"],
            "slide_reference": question["slide_reference"]
        })

    result = {
        "score": score,
        "total": len(quiz["questions"]),
        "percentage": round(score / len(quiz["questions"]) * 100),
        "questions": results
    }

    quiz_sessions[quiz_id]["result"] = result

    return render_template(
        "results.html",
        result=result,
        filename=quiz_sessions[quiz_id]["filename"]
    )

@app.errorhandler(413)
def file_too_large(error):
    return render_template(
        "index.html",
        error="The PDF is too large. Maximum file size is 10 MB."
    ), 413


if __name__ == "__main__":
    app.run(debug=True)
