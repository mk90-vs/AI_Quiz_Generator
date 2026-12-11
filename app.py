import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL_NAME = "openai/gpt-oss-120b"

st.set_page_config(page_title="AI Quiz Generator", page_icon="📝", layout="centered")
st.title("AI Quiz Generator")
st.caption(f"Powered by Groq API • Model: `{MODEL_NAME}`")

api_key = os.getenv("GROQ_API_KEY") or st.text_input(
    "Enter your Groq API Key", type="password", help="Get a key at console.groq.com"
)

topic = st.text_input("Quiz Topic", placeholder="e.g., Data Structures, World Geography, Photosynthesis")
col1, col2 = st.columns(2)
with col1:
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
with col2:
    num_questions = st.slider("Number of Questions", min_value=1, max_value=10, value=5)


def generate_quiz(client: Groq, quiz_topic: str, level: str, count: int) -> list[dict]:
    prompt = f"""Create a {count}-question multiple-choice quiz about "{quiz_topic}" at the "{level}" difficulty level.
Return ONLY valid JSON matching this exact structure:
{{
  "questions": [
    {{
      "question": "Question text here",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Option A",
      "explanation": "Brief explanation of why this is correct"
    }}
  ]
}}"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You are a helpful quiz generator that outputs strictly valid JSON."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.5,
    )
    raw_content = response.choices[0].message.content
    data = json.loads(raw_content)
    return data.get("questions", [])


if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please provide a Groq API key first.")
    elif not topic.strip():
        st.error("Please enter a quiz topic.")
    else:
        with st.spinner("Generating your quiz with GPT-OSS 120B..."):
            try:
                groq_client = Groq(api_key=api_key)
                questions = generate_quiz(groq_client, topic.strip(), difficulty, num_questions)
                if not questions:
                    st.warning("No questions were returned. Try generating again.")
                else:
                    st.session_state.quiz = questions
                    st.session_state.submitted = False
            except Exception as exc:
                st.error(f"Failed to generate quiz: {exc}")

if "quiz" in st.session_state and st.session_state.quiz:
    user_answers = {}
    for idx, item in enumerate(st.session_state.quiz):
        st.subheader(f"Q{idx + 1}. {item['question']}")
        user_answers[idx] = st.radio(
            "Choose an answer:",
            item["options"],
            key=f"q_{idx}",
            index=None,
        )

    if st.button("Submit Answers"):
        st.session_state.submitted = True

    if st.session_state.get("submitted"):
        score = 0
        st.divider()
        st.subheader("Results")
        for idx, item in enumerate(st.session_state.quiz):
            chosen = user_answers.get(idx)
            correct = item["answer"]
            is_right = chosen == correct
            if is_right:
                score += 1
            status = "Correct" if is_right else f"Incorrect (Answer: {correct})"
            st.markdown(f"**Q{idx + 1}:** {status}")
            st.caption(item.get("explanation", ""))
        st.success(f"Your Score: {score} / {len(st.session_state.quiz)}")
