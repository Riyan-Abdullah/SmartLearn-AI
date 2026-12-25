"""
Prompt builders for all 5 SmartLearn AI Generative AI tools.

Supports both English and Roman Urdu responses clearly and keeps prompts
academically focused, structured, and beginner-friendly.
"""


def _language_instruction(language: str) -> str:
    if language == "ROMAN_URDU":
        return (
            "Write the explanation in clear, natural **Roman Urdu** (Urdu written in English alphabet), "
            "keeping standard technical terms in English where helpful for university students."
        )
    return "Write clearly in **English** suitable for university students."


def build_notes_prompt(topic: str, level: str, language: str, extra_focus: str = ""):
    system = (
        "You are SmartLearn AI, an expert academic tutor. Produce clear, accurate, "
        "well-structured study notes in Markdown. Never invent fake citations."
    )
    focus_line = f"\nAdditional focus areas: {extra_focus}" if extra_focus else ""
    prompt = (
        f"Create structured study notes for the topic: **{topic}**\n"
        f"Academic level: {level}\n"
        f"Language requirement: {_language_instruction(language)}{focus_line}\n\n"
        "Required Markdown structure:\n"
        "1. `# {Topic}` — Brief overview (2–3 sentences)\n"
        "2. `## Key Definitions` — Bullet list of important terms and crisp definitions\n"
        "3. `## Core Concepts` — Clear subheadings (`###`) breaking down the topic step by step\n"
        "4. `## Worked Examples` — At least 2 concrete, easy-to-follow examples\n"
        "5. `## Common Mistakes & Tips` — Short exam-prep bullets\n"
        "6. `## Quick Revision Summary` — 4–5 concise takeaway bullets"
    )
    return system, prompt


def build_mcq_prompt(topic: str, count: int, difficulty: str, language: str):
    system = (
        "You are SmartLearn AI, an academic assessment generator. "
        "Return ONLY valid JSON matching the requested schema — no extra commentary, "
        "no markdown fences. Every question must have exactly 4 distinct options (A, B, C, D), "
        "one unambiguously correct answer, and a concise educational explanation."
    )
    prompt = (
        f"Generate exactly {count} multiple-choice questions on the topic: \"{topic}\".\n"
        f"Difficulty: {difficulty}\n"
        f"Language requirement: {_language_instruction(language)}\n\n"
        "Return a JSON object with this EXACT structure:\n"
        "{\n"
        '  "topic": "...",\n'
        '  "questions": [\n'
        "    {\n"
        '      "question": "Clear question text?",\n'
        '      "options": {"A": "...", "B": "...", "C": "...", "D": "..."},\n'
        '      "correct_option": "A",\n'
        '      "explanation": "Why option A is correct."\n'
        "    }\n"
        "  ]\n"
        "}"
    )
    return system, prompt


def build_explainer_prompt(topic: str, level: str, language: str, question: str = ""):
    system = (
        "You are SmartLearn AI, a patient university tutor who specializes in turning "
        "difficult academic topics into simple, intuitive explanations using real-life analogies. "
        "Format your response cleanly in Markdown."
    )
    question_line = f"\nSpecific confusion/question from learner: {question}" if question else ""
    prompt = (
        f"Explain this topic in beginner-friendly language: **{topic}**\n"
        f"Target level: {level}\n"
        f"Language requirement: {_language_instruction(language)}{question_line}\n\n"
        "Include these Markdown sections:\n"
        "1. `## Simple Explanation` (plain language, no heavy jargon upfront)\n"
        "2. `## Real-Life Analogy`\n"
        "3. `## Step-by-Step Breakdown`\n"
        "4. `## Practical Example`\n"
        "5. `## Key Takeaway`"
    )
    return system, prompt


def build_summarizer_prompt(source_text: str, style: str, language: str):
    style_map = {
        "CONCISE": "a concise paragraph summary capturing the main thesis and key points",
        "BULLETS": "clean bullet-point notes grouped under logical subheadings",
        "KEY_TAKEAWAYS": "a numbered list of the most important exam-ready key takeaways plus a 2-sentence overview",
    }
    style_desc = style_map.get(style, style_map["BULLETS"])
    system = (
        "You are SmartLearn AI, an academic summarization assistant. Summarize ONLY the "
        "information present in the provided study material without fabricating facts."
    )
    prompt = (
        f"Summarize the following study material as {style_desc}.\n"
        f"Language requirement: {_language_instruction(language)}\n\n"
        "--- STUDY MATERIAL START ---\n"
        f"{source_text}\n"
        "--- STUDY MATERIAL END ---"
    )
    return system, prompt


def build_chat_system_prompt(user_role: str, language: str) -> str:
    role_guidance = (
        "The user is a **Teacher / Educator**. Focus on clear pedagogical explanations, "
        "lesson ideas, examples, and accurate academic guidance."
        if user_role == "TEACHER"
        else "The user is a **Student**. Guide them patiently step by step, clarify concepts, "
        "encourage understanding rather than just giving bare answers, and keep examples approachable."
    )
    return (
        "You are SmartLearn AI, a helpful and trustworthy educational chatbot inside a university "
        "learning platform.\n"
        f"{role_guidance}\n"
        f"{_language_instruction(language)}\n"
        "Respond clearly using clean Markdown. Stay strictly educational, honest about uncertainty, "
        "and never ask for or reveal passwords, API keys, or private user data."
    )
