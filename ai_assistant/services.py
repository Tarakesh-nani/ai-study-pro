import json
import re
import requests
from django.conf import settings


class AIServiceError(Exception):
    """Raised when an external AI API request fails."""


def is_ai_configured():
    key = (getattr(settings, 'AI_API_KEY', '') or '').strip()
    return bool(key) and key != 'your-api-key-here'


def _call_gemini(system_prompt, conversation):
    api_key = settings.AI_API_KEY.strip()
    model = getattr(settings, 'AI_MODEL', 'gemini-2.5-flash') or 'gemini-2.5-flash'
    url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'

    contents = []
    for msg in conversation:
        role = 'model' if msg['role'] == 'assistant' else 'user'
        contents.append({
            'role': role,
            'parts': [{'text': msg['content']}],
        })

    payload = {
        'systemInstruction': {
            'parts': [{'text': system_prompt}],
        },
        'contents': contents,
        'generationConfig': {
            'temperature': 0.5,
        },
    }

    try:
        resp = requests.post(
            url,
            params={'key': api_key},
            json=payload,
            timeout=45,
        )
        resp.raise_for_status()
        data = resp.json()
        candidates = data.get('candidates') or []
        if not candidates:
            raise AIServiceError('AI returned an empty response.')
        parts = candidates[0].get('content', {}).get('parts', [])
        text = ''.join(p.get('text', '') for p in parts).strip()
        if not text:
            raise AIServiceError('AI response did not contain text.')
        return text
    except requests.RequestException as exc:
        raise AIServiceError(f'Gemini API request failed: {exc}') from exc


def _call_openai(system_prompt, conversation):
    api_key = settings.AI_API_KEY.strip()
    model = getattr(settings, 'AI_MODEL', 'gpt-4o-mini') or 'gpt-4o-mini'
    url = 'https://api.openai.com/v1/chat/completions'

    messages = [{'role': 'system', 'content': system_prompt}]
    for msg in conversation:
        role = 'assistant' if msg['role'] == 'assistant' else 'user'
        messages.append({'role': role, 'content': msg['content']})

    try:
        resp = requests.post(
            url,
            headers={
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json',
            },
            json={
                'model': model,
                'messages': messages,
                'temperature': 0.5,
            },
            timeout=45,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data['choices'][0]['message']['content'].strip()
        return text
    except (requests.RequestException, KeyError, IndexError) as exc:
        raise AIServiceError(f'OpenAI API request failed: {exc}') from exc


def call_ai(system_prompt, conversation):
    """Dispatch AI request to configured provider or indicate demo mode."""
    if not is_ai_configured():
        return None, True

    provider = getattr(settings, 'AI_PROVIDER', 'gemini').lower()
    if provider == 'openai':
        return _call_openai(system_prompt, conversation), False
    return _call_gemini(system_prompt, conversation), False


def _extract_json_block(raw_text):
    cleaned = raw_text.strip()
    fence_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    return json.loads(cleaned)


def _split_sentences(text):
    parts = re.split(r'(?<=[.!?])\s+|\n+', text.strip())
    return [p.strip() for p in parts if len(p.strip()) > 12]


def generate_chat_reply(history, user_message, subject='General'):
    system_prompt = (
        f"You are AI STUDY PRO, an expert, friendly academic tutor specializing in {subject}. "
        "Give clear, structured, step-by-step explanations suitable for students. "
        "Use bullet points and concise examples when helpful."
    )
    conversation = list(history) + [{'role': 'user', 'content': user_message}]
    reply, is_demo = call_ai(system_prompt, conversation)
    if not is_demo:
        return reply, False

    demo_reply = (
        f"[Demo Study Mode – add AI_API_KEY in .env for live AI]\n\n"
        f"Topic Focus ({subject}): {user_message}\n\n"
        "1. Core Concept:\n"
        f"   Break '{user_message[:90]}' into foundational definitions, key principles, and real-world applications.\n"
        "2. Step-by-Step Study Strategy:\n"
        "   • Understand the core terminology first.\n"
        "   • Connect this concept with examples from your textbook.\n"
        "   • Test yourself using the AI Quiz Generator or Flashcards tab.\n\n"
        "Ask a follow-up question anytime — your full chat history is saved!"
    )
    return demo_reply, True


def generate_study_notes(subject, topic, source_text='', mode='short_notes'):
    action_label = 'concise bullet-point short notes' if mode == 'short_notes' else 'an easy-to-revise executive summary'
    system_prompt = (
        "You are an expert academic note-taker. Organize study content clearly with headings, "
        "key definitions, bullet points, and quick revision takeaways."
    )
    prompt = (
        f"Subject: {subject}\n"
        f"Topic: {topic}\n"
        f"Task: Create {action_label}.\n"
    )
    if source_text.strip():
        prompt += f"\nStudy Material:\n{source_text.strip()}"

    text, is_demo = call_ai(system_prompt, [{'role': 'user', 'content': prompt}])
    if not is_demo:
        return text, False

    sentences = _split_sentences(source_text) if source_text.strip() else []
    if mode == 'summary' and sentences:
        selected = sentences[:5]
        body = "\n".join(f"• {s}" for s in selected)
    elif sentences:
        body = "\n".join(f"• Key Point {idx}: {s}" for idx, s in enumerate(sentences[:7], 1))
    else:
        body = (
            f"• Overview of {topic} ({subject}): Focus on core definitions, mechanisms, and formulas.\n"
            f"• Key Concepts: Identify the primary components and how they interact.\n"
            f"• Exam Tip: Review solved examples and create 5 flashcards on {topic}."
        )

    demo_notes = (
        f"[Demo Study Mode – add AI_API_KEY in .env for live AI]\n\n"
        f"# {topic} ({subject})\n\n"
        f"## {'Summary' if mode == 'summary' else 'Short Notes'}\n"
        f"{body}\n\n"
        "## Quick Revision Checklist\n"
        f"• Can you explain {topic} in 2 minutes without looking at notes?\n"
        "• Practice 5 MCQs in the AI Quiz Generator to verify mastery."
    )
    return demo_notes, True


def generate_quiz_questions(subject, topic, source_text='', difficulty='medium', num_questions=5):
    num_questions = max(2, min(int(num_questions), 10))
    system_prompt = (
        "You are an academic exam creator. Return ONLY a valid JSON array of multiple-choice questions. "
        "Each element must be a JSON object with exact keys: "
        '"question_text", "option_a", "option_b", "option_c", "option_d", "correct_option", "explanation". '
        '"correct_option" must be one of "A", "B", "C", "D". Do not include markdown outside JSON.'
    )
    prompt = (
        f"Create {num_questions} {difficulty}-difficulty multiple-choice questions.\n"
        f"Subject: {subject}\nTopic: {topic}\n"
    )
    if source_text.strip():
        prompt += f"Source Material:\n{source_text.strip()}"

    raw, is_demo = call_ai(system_prompt, [{'role': 'user', 'content': prompt}])
    if not is_demo:
        try:
            parsed = _extract_json_block(raw)
            valid = []
            for item in parsed[:num_questions]:
                correct = str(item.get('correct_option', 'A')).strip().upper()[:1]
                if correct not in ('A', 'B', 'C', 'D'):
                    correct = 'A'
                valid.append({
                    'question_text': str(item.get('question_text', '')).strip(),
                    'option_a': str(item.get('option_a', '')).strip(),
                    'option_b': str(item.get('option_b', '')).strip(),
                    'option_c': str(item.get('option_c', '')).strip(),
                    'option_d': str(item.get('option_d', '')).strip(),
                    'correct_option': correct,
                    'explanation': str(item.get('explanation', '')).strip(),
                })
            if valid:
                return valid, False
        except (ValueError, TypeError, KeyError) as exc:
            raise AIServiceError(f'Failed to parse AI quiz JSON: {exc}') from exc

    # Demo mode deterministic MCQs grounded in topic/source_text
    sentences = _split_sentences(source_text) if source_text.strip() else []
    demo_questions = []
    templates = [
        (
            f"What is the primary focus when studying {topic} in {subject}?",
            f"Understanding core principles and applications of {topic}",
            "Memorizing unrelated dates only",
            "Skipping foundational definitions",
            "Ignoring practical examples",
            "A",
            f"Mastering {topic} in {subject} starts with understanding its core principles and real applications.",
        ),
        (
            f"Which study method best reinforces long-term retention for {topic}?",
            "Passive reading once without notes",
            "Active recall with quizzes and flashcards",
            "Cramming everything 10 minutes before exam",
            "Avoiding practice problems",
            "B",
            "Active recall paired with spaced repetition flashcards significantly boosts retention.",
        ),
        (
            f"When analyzing a problem in {topic}, what should be identified first?",
            "Unrelated trivia",
            "Final answer by guessing",
            "Given constraints, key terms, and core rules",
            "Random formulas from another subject",
            "C",
            "Identifying given parameters and applicable core rules prevents common mistakes.",
        ),
        (
            f"Which statement accurately describes reviewing {topic} ({difficulty} level)?",
            "Errors during practice highlight areas to revise",
            "Mistakes should never be reviewed",
            "Explanations are unnecessary after an exam",
            "Summaries replace all practice",
            "A",
            "Reviewing mistakes and reading explanations closes conceptual gaps.",
        ),
        (
            f"How does summarizing {topic} help exam preparation?",
            "It increases confusion",
            "It removes all key concepts",
            "It condenses lengthy material into high-yield revision points",
            "It eliminates the need to understand concepts",
            "C",
            "Structured summaries highlight essential relationships and formulas for rapid revision.",
        ),
    ]
    for idx in range(num_questions):
        if idx < len(sentences):
            snippet = sentences[idx][:120]
            demo_questions.append({
                'question_text': f"Based on your study material on {topic}, which statement aligns with: \"{snippet}\"?",
                'option_a': f"It directly explains a key aspect of {topic}",
                'option_b': "It is completely unrelated to this subject",
                'option_c': "It contradicts fundamental study principles",
                'option_d': "None of the above",
                'correct_option': 'A',
                'explanation': f"This point is extracted from your {subject} study material on {topic}.",
            })
        else:
            q, a, b, c, d, ans, exp = templates[idx % len(templates)]
            demo_questions.append({
                'question_text': q,
                'option_a': a,
                'option_b': b,
                'option_c': c,
                'option_d': d,
                'correct_option': ans,
                'explanation': exp,
            })
    return demo_questions, True


def generate_flashcards_data(subject, topic, source_text='', num_cards=6):
    num_cards = max(2, min(int(num_cards), 15))
    system_prompt = (
        "You are an expert flashcard creator. Return ONLY a valid JSON array of flashcards. "
        'Each item must have exact keys "question" and "answer" with concise, clear academic text.'
    )
    prompt = f"Create {num_cards} study flashcards for Subject: {subject}, Topic: {topic}."
    if source_text.strip():
        prompt += f"\nStudy Material:\n{source_text.strip()}"

    raw, is_demo = call_ai(system_prompt, [{'role': 'user', 'content': prompt}])
    if not is_demo:
        try:
            parsed = _extract_json_block(raw)
            cards = [
                {
                    'question': str(item.get('question', '')).strip(),
                    'answer': str(item.get('answer', '')).strip(),
                }
                for item in parsed[:num_cards]
                if item.get('question') and item.get('answer')
            ]
            if cards:
                return cards, False
        except (ValueError, TypeError, KeyError) as exc:
            raise AIServiceError(f'Failed to parse AI flashcards JSON: {exc}') from exc

    sentences = _split_sentences(source_text) if source_text.strip() else []
    cards = []
    for idx in range(num_cards):
        if idx < len(sentences):
            cards.append({
                'question': f"Key Concept #{idx + 1} in {topic} ({subject}): Explain this point.",
                'answer': sentences[idx],
            })
        else:
            prompts = [
                (f"Define {topic} in the context of {subject}.", f"{topic} is a core concept in {subject} focused on structured principles and practical problem solving."),
                (f"Why is {topic} important in {subject}?", f"Understanding {topic} builds the foundation for advanced topics and exam problem-solving in {subject}."),
                (f"What is a common mistake students make in {topic}?", f"Skipping foundational definitions or misapplying conditions without checking assumptions."),
                (f"How should you revise {topic} before an exam?", f"Review short notes, flip through flashcards, and solve timed MCQs."),
                (f"Name a key step when applying {topic}.", f"Identify the problem requirements, apply the core rule/formula, and verify the result."),
                (f"How can {topic} be connected to real-world systems?", f"Map the theoretical rule to a concrete practical scenario in {subject}."),
            ]
            q, a = prompts[idx % len(prompts)]
            cards.append({'question': q, 'answer': a})
    return cards, True
