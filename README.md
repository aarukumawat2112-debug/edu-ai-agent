# 🎓 EduAI – AI Study Assistant

EduAI is a Streamlit app that turns any PDF, TXT, or DOCX file into an interactive study kit. Upload your notes and instantly generate a quiz, a set of flashcards, and an audio summary — powered by Groq's LLaMA 3.3 70B model.

## ✨ Features

- **📁 Multi-format upload** — supports `.pdf`, `.txt`, and `.docx` files
- **📝 Auto-generated quiz** — multiple-choice questions with adjustable count (3–10) and difficulty (easy/medium/hard), instant scoring, and per-question explanations
- **📇 Flashcards** — front/back study cards (4–15) with a flip-through viewer and an expandable full list
- **🔊 Audio summary** — a 5-sentence summary of your content converted to speech (via gTTS) that plays right in the browser
- **📊 Progress tracking** — quiz scores are saved to a local SQLite database and shown in the sidebar across sessions

## 🛠️ Tech Stack

| Component | Library |
|---|---|
| Web UI | [Streamlit](https://streamlit.io/) |
| LLM | [LangChain](https://www.langchain.com/) + [Groq](https://groq.com/) (`llama-3.3-70b-versatile`) |
| PDF parsing | PyPDF2 |
| DOCX parsing | python-docx |
| Text-to-speech | gTTS (Google Text-to-Speech) |
| Storage | SQLite |

## 📋 Requirements

- Python 3.9+
- A [Groq API key](https://console.groq.com/keys)
- Internet connection (required for the Groq API and gTTS)

## 📦 Installation

1. Clone or download this repository.
2. Install dependencies:

   ```bash
   pip install streamlit PyPDF2 gtts langchain-groq langchain-core python-docx python-dotenv
   ```

3. Create a `.env` file in the project root with your Groq API key:

   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```

## 🚀 Usage

Run the app with:

```bash
streamlit run app.py
```

Then in the browser:

1. Upload a `.pdf`, `.txt`, or `.docx` file.
2. Adjust quiz length, difficulty, and flashcard count from the sidebar.
3. Use the three tabs to:
   - **Quiz** — generate questions, answer them, and submit for a score
   - **Flashcards** — generate cards and flip through them
   - **Audio Summary** — generate and listen to a spoken summary
4. Check the sidebar for your quiz history and progress over time.

> Note: text extraction is capped at the first 4,000 characters of the uploaded file to keep generation fast and within model limits.

## 🗄️ Data Storage

Quiz results are stored locally in a `study_data.db` SQLite file (created automatically on first run) with the following schema:

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER | Primary key |
| `topic` | TEXT | Uploaded file name |
| `score` | INTEGER | Number of correct answers |
| `total` | INTEGER | Total number of questions |
| `date` | TEXT | Timestamp of the quiz attempt |

## ⚠️ Known Limitations

- Only the first 4,000 characters of an uploaded document are used for generation.
- Quiz/flashcard generation expects the LLM to return strict JSON — unusual or malformed model output can occasionally cause a parsing error (shown in the UI).
- Audio generation requires an active internet connection (gTTS calls Google's TTS service).
- No multi-user support — progress data is shared across anyone using the same local database file.

## 📁 Project Structure

```
.
├── app.py              # Main Streamlit application
├── study_data.db        # SQLite database (auto-created)
├── .env                  # Environment variables (GROQ_API_KEY)
└── README.md
```

## 📄 License

Add your preferred license here (e.g., MIT).
