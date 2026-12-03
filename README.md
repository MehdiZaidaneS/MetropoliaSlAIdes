# Metropolia SlAIdes

This is a web application that turns lecture slides into interactive quizzes. Upload a PDF, let the application extract its content, and generate questions to help you review and test your understanding of the material.

## How it works:

- **1. PDF upload:** Upload lecture slides in PDF format.
- **2. Text extraction:** Extract text from PDF pages using PyMuPDF.
- **3. AI-powered quiz generation:** Use Google's Gemini API to generate a quiz based on the uploaded material.
- **4. Different question types:** Generate multiple-choice, true/false, and short-answer questions.
- **5. Explanations and references:** Review explanations and the relevant PDF slide/page references where available.
- **6. Results page:** Review your answers and see your quiz results after completing the quiz.

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Main programming language |
| Flask | Web application framework |
| HTML | Page structure and templates |
| CSS | Styling and layout |
| PyMuPDF | Extracting text from PDF files |
| Google Gemini API (`google-genai`) | AI quiz generation |

## Demonstration

### Landing Page
![LandingPage](static/images/LandingPage.png)

### Generated Quiz
![Quiz1](static/images/Quiz1.png)
![Quiz2](static/images/Quiz2.png)

### Quiz Results
![Results](static/images/Review.png)
![Results2](static/images/Review2.png)

