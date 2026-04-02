import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-2.5-flash")  # ✅ latest model


def get_book_summary(book_title: str, book_description: str) -> str:
    prompt = f"""You are a helpful bookstore assistant.
Write a clear, engaging 3-4 sentence summary for the following book.

Title: {book_title}
Description: {book_description}

Summary:"""

    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception:
        return "AI summary unavailable at this time."