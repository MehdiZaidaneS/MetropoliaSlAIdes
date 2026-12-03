
import os
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel


class QuizQuestion(BaseModel):
    type: Literal["multiple_choice", "true_false", "short_answer"]
    question: str
    options: list[str]
    correct_answer: str
    explanation: str
    slide_reference: int


class QuizResponse(BaseModel):
    questions: list[QuizQuestion]


def generate_quiz(pages, num_questions=10, difficulty="medium"):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing from your .env file.")

    if not 3 <= num_questions <= 20:
        raise ValueError("Choose between 3 and 20 questions.")

    if difficulty not in ["easy", "medium", "hard"]:
        raise ValueError("Invalid difficulty level.")

    # Preserve the original PDF page numbers.
    slide_content = "\n\n".join(
        f"PAGE {page['page']}:\n{page['text']}"
        for page in pages
    )

    if len(slide_content) > 80000:
        raise ValueError(
            "This PDF contains too much text. Please upload a shorter document."
        )

    client = genai.Client(api_key=api_key)

    instructions = """
    You are an educational quiz generator.

    Generate questions using ONLY the supplied lecture material.

    Requirements:
    1. Generate exactly the requested number of questions.
    2. Include all three question types:
       - multiple_choice
       - true_false
       - short_answer
    3. Distribute the question types as evenly as possible.
    4. Match the requested difficulty.
    5. Test meaningful concepts from the lecture material.
    6. Do not invent facts or use outside knowledge.
    7. Every question must reference a valid PDF page number.
    8. Explanations must clarify why the answer is correct.
    9. Avoid repeating the same concept.

    Question format rules:

    MULTIPLE CHOICE:
    - Exactly four answer options.
    - correct_answer must exactly match one option.

    TRUE/FALSE:
    - Options must be exactly ["True", "False"].
    - correct_answer must be "True" or "False".

    SHORT ANSWER:
    - Options must be an empty list.
    - correct_answer must contain a concise expected answer.

    Return questions based on the provided lecture material.
    """

    prompt = f"""
    {instructions}

    Generate exactly {num_questions} questions.
    Difficulty: {difficulty}

    Here is the extracted lecture material:

    {slide_content}
    """

    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=QuizResponse,
            temperature=0.4,
            max_output_tokens=8192
        )
    )

    # Convert the response into our Pydantic model.
    if response.parsed is not None:
        quiz = QuizResponse.model_validate(response.parsed)
    elif response.text:
        quiz = QuizResponse.model_validate_json(response.text)
    else:
        raise ValueError("Gemini did not return a valid quiz.")

    # Validate the generated quiz before returning it.
    if len(quiz.questions) != num_questions:
        raise ValueError("Gemini returned an incorrect number of questions. Please try again.")

    valid_pages = {page["page"] for page in pages}

    for question in quiz.questions:

        if question.slide_reference not in valid_pages:
            raise ValueError(
                "Gemini returned an invalid PDF page reference. Please try again."
            )

        if question.type == "multiple_choice":
            if len(question.options) != 4:
                raise ValueError("A multiple-choice question must have four options.")

            if question.correct_answer not in question.options:
                raise ValueError("The correct answer must match one of the options.")

        elif question.type == "true_false":
            if question.options != ["True", "False"]:
                raise ValueError("Invalid true/false options.")

            if question.correct_answer not in ["True", "False"]:
                raise ValueError("Invalid true/false answer.")

        elif question.type == "short_answer":
            if question.options:
                raise ValueError("Short-answer questions must not have options.")

    return quiz
