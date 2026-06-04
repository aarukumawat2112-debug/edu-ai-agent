import streamlit as st
import sqlite3
import os
from dotenv import load_dotenv
from PyPDF2 import PdfReader
from gtts import gTTS
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
import json
import tempfile
from datetime import datetime

load_dotenv()

def init_db():
    conn = sqlite3.connect("study_data.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS progress
                 (id INTEGER PRIMARY KEY, topic TEXT, score INTEGER,
                  total INTEGER, date TEXT)""")
    conn.commit()
    conn.close()

def save_score(topic, score, total):
    conn = sqlite3.connect("study_data.db")
    c = conn.cursor()
    c.execute("INSERT INTO progress (topic,score,total,date) VALUES (?,?,?,?)",
              (topic, score, total, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()

def get_progress():
    conn = sqlite3.connect("study_data.db")
    c = conn.cursor()
    c.execute("SELECT topic,score,total,date FROM progress ORDER BY id DESC LIMIT 10")
    rows = c.fetchall()
    conn.close()
    return rows

def extract_text(uploaded_file):
    text = ""
    if uploaded_file.name.endswith(".pdf"):
        reader = PdfReader(uploaded_file)
        for page in reader.pages:
            text += page.extract_text() or ""
    elif uploaded_file.name.endswith(".txt"):
        text = uploaded_file.read().decode("utf-8")
    elif uploaded_file.name.endswith(".docx"):
        from docx import Document
        doc = Document(uploaded_file)
        text = "\n".join([p.text for p in doc.paragraphs])
    return text[:4000]

from langchain_groq import ChatGroq

def get_llm():
    return ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0.7
    )

def generate_quiz(text, num_q, difficulty):
    llm = get_llm()
    prompt = f"""You are an educational quiz generator.
Create {num_q} {difficulty}-difficulty questions from this text.
Return ONLY a valid JSON array, no extra text, no markdown:
[
  {{
    "question": "...",
    "type": "mcq",
    "options": ["A) ...", "B) ...", "C) ...", "D) ..."],
    "answer": "A",
    "explanation": "..."
  }}
]
TEXT: {text}"""
    response = llm.invoke([HumanMessage(content=prompt)])
    raw = response.content.strip().replace("```json","").replace("```","").strip()
    return json.loads(raw)

def generate_flashcards(text, num):
    llm = get_llm()
    prompt = f"""Create {num} flashcards from this text.
Return ONLY a valid JSON array, no extra text:
[{{"front": "Question or term", "back": "Answer or definition"}}]
TEXT: {text}"""
    response = llm.invoke([HumanMessage(content=prompt)])
    raw = response.content.strip().replace("```json","").replace("```","").strip()
    return json.loads(raw)

def generate_summary(text):
    llm = get_llm()
    prompt = f"""Summarize this content in 5 clear sentences for audio playback.
TEXT: {text}"""
    response = llm.invoke([HumanMessage(content=prompt)])
    return response.content.strip()

def text_to_audio(text):
    tts = gTTS(text=text, lang="en", slow=False)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
        tts.save(f.name)
        return f.name

# ─── UI ────────────────────────────────────────────────────────
def main():
    init_db()
    st.set_page_config(page_title="EduAI", page_icon="🎓", layout="wide")
    st.title("🎓 EduAI – AI Study Assistant")
    st.caption("PDF/TXT upload karo → Quiz, Flashcards aur Audio summary pao")

    with st.sidebar:
        st.header("⚙️ Settings")
        num_q = st.slider("Quiz questions", 3, 10, 5)
        difficulty = st.selectbox("Difficulty", ["easy", "medium", "hard"], index=1)
        num_fc = st.slider("Flashcards", 4, 15, 8)
        st.markdown("---")
        st.header("📊 Progress")
        rows = get_progress()
        if rows:
            for topic, score, total, date in rows:
                pct = int((score/total)*100) if total else 0
                st.markdown(f"**{topic[:20]}** — {score}/{total} ({pct}%)")
                st.progress(pct/100)
                st.caption(date)
        else:
            st.info("Abhi tak koi quiz nahi liya.")

    uploaded_file = st.file_uploader(
        "📁 Apni study file upload karo",
        type=["pdf","txt","docx"]
    )

    if not uploaded_file:
        st.info("Upar file upload karo shuru karne ke liye.")
        return

    with st.spinner("File padh raha hai..."):
        text = extract_text(uploaded_file)

    if not text.strip():
        st.error("File se text nahi mila. Doosri file try karo.")
        return

    st.success(f"✅ {len(text)} characters padhe — **{uploaded_file.name}** se")

    with st.expander("👁️ Text preview dekho"):
        st.text(text[:800] + ("..." if len(text)>800 else ""))

    st.markdown("---")
    tab1, tab2, tab3 = st.tabs(["📝 Quiz", "📇 Flashcards", "🔊 Audio Summary"])

    # ── QUIZ TAB ──
    with tab1:
        st.subheader("📝 Auto Quiz")
        if st.button("🚀 Quiz Banao", type="primary"):
            with st.spinner("Questions ban rahe hain..."):
                try:
                    qs = generate_quiz(text, num_q, difficulty)
                    st.session_state.questions = qs
                    st.session_state.answers = {}
                    st.session_state.submitted = False
                except Exception as e:
                    st.error(f"Error: {e}")

        if "questions" in st.session_state and not st.session_state.get("submitted"):
            with st.form("quiz"):
                for i, q in enumerate(st.session_state.questions):
                    st.markdown(f"**Q{i+1}. {q['question']}**")
                    st.session_state.answers[i] = st.radio(
                        "", q["options"], key=f"q{i}", label_visibility="collapsed"
                    )
                if st.form_submit_button("✅ Submit"):
                    st.session_state.submitted = True

        if st.session_state.get("submitted"):
            qs = st.session_state.questions
            score = 0
            for i, q in enumerate(qs):
                ans = st.session_state.answers.get(i, "")
                correct = ans.startswith(q["answer"]) if q["type"]=="mcq" else ans==q["answer"]
                if correct:
                    score += 1
                    st.success(f"Q{i+1} ✅ Sahi!")
                else:
                    st.error(f"Q{i+1} ❌ Galat — Sahi answer: **{q['answer']}**")
                with st.expander(f"Q{i+1} ka explanation"):
                    st.info(q.get("explanation",""))
            pct = int((score/len(qs))*100)
            st.metric("Tumhara Score", f"{score}/{len(qs)}", f"{pct}%")
            save_score(uploaded_file.name, score, len(qs))
            if st.button("🔄 Dobara Quiz Lo"):
                del st.session_state["questions"]
                del st.session_state["submitted"]
                st.rerun()

    # ── FLASHCARDS TAB ──
    with tab2:
        st.subheader("📇 Flashcards")
        if st.button("🃏 Flashcards Banao", type="primary"):
            with st.spinner("Flashcards ban rahe hain..."):
                try:
                    cards = generate_flashcards(text, num_fc)
                    st.session_state.flashcards = cards
                    st.session_state.card_idx = 0
                    st.session_state.show_back = False
                except Exception as e:
                    st.error(f"Error: {e}")

        if "flashcards" in st.session_state:
            cards = st.session_state.flashcards
            idx = st.session_state.card_idx
            card = cards[idx]
            st.markdown(f"**Card {idx+1} / {len(cards)}**")
            if not st.session_state.show_back:
                st.info(f"**Sawal:** {card['front']}")
                if st.button("👁️ Jawab Dekho"):
                    st.session_state.show_back = True
                    st.rerun()
            else:
                st.success(f"**Jawab:** {card['back']}")
                if st.button("🔄 Card Palto"):
                    st.session_state.show_back = False
                    st.rerun()
            c1, c2 = st.columns(2)
            with c1:
                if st.button("⬅️ Pehla") and idx > 0:
                    st.session_state.card_idx = idx - 1
                    st.session_state.show_back = False
                    st.rerun()
            with c2:
                if st.button("Agla ➡️") and idx < len(cards)-1:
                    st.session_state.card_idx = idx + 1
                    st.session_state.show_back = False
                    st.rerun()
            st.markdown("---")
            st.markdown("**Saare Cards:**")
            for i, c in enumerate(cards):
                with st.expander(f"Card {i+1}: {c['front'][:50]}"):
                    st.write(f"**Jawab:** {c['back']}")

    # ── AUDIO TAB ──
    with tab3:
        st.subheader("🔊 Audio Summary")
        if st.button("🎙️ Audio Summary Banao", type="primary"):
            with st.spinner("Summary aur audio ban rahi hai..."):
                try:
                    summary = generate_summary(text)
                    st.info(f"**Summary:**\n\n{summary}")
                    audio_file = text_to_audio(summary)
                    with open(audio_file, "rb") as f:
                        st.audio(f.read(), format="audio/mp3")
                    os.unlink(audio_file)
                except Exception as e:
                    st.error(f"Error: {e}")

if __name__ == "__main__":
    main()