"""
human_voice.py — makes the interviewer sound like a person instead of a template.

Why the old questions all felt the same
  1. Every prompt forced "1-2 sentences, under 25 words" and listed the same sample openers ("Walk me through...",
     "How do you approach..."), so the model copied them every turn.
  2. The "what the candidate just said" it reacted to was the PREVIOUS turn's evaluation (scoring runs in the
     background), so reactions were often about the wrong answer.
  3. Anti-repetition only said "don't repeat" without showing which openers and ideas were already used.
  4. Fallback and transition lines were fixed strings ("Sure! To put it simply:", "No worries at all! ...").

What this module does
  - one consistent persona (Ava) with a real speaking style
  - a rotating set of question MOVES (story, debug scenario, trade-off, what-if, quick check, push-back ...) chosen from
    the candidate's last score and the topic, never repeating the last three
  - a varied way of REACTING to the last answer (sometimes no reaction at all) and a random LENGTH target
  - the last few exchanges and every opener already used, so the model can build on the real conversation
  - a similarity check on the result (same opening words / same idea -> regenerate once -> varied fallback)
"""
import random
import re
from typing import Any, Dict, List, Optional, Tuple

PERSONA = (
    "You are Ava, a senior software engineer who volunteers to interview students for placements. You are in a live voice "
    "conversation, so you talk the way people really talk: contractions, natural rhythm, sometimes a short question and "
    "sometimes a slightly longer one with a little context. You are warm and genuinely curious, you notice specifics in "
    "what the candidate says and build on them, and you are honest: if an answer was thin you probe it kindly, if it was "
    "good you can say so briefly and then raise the bar.\n"
    "RULES OF SPEECH:\n"
    "- Output only what you would say out loud. No labels, no lists, no markdown, no emojis, no stage directions.\n"
    "- Never announce structure ('question 3', 'next round', 'moving on to the HR section', 'according to your resume').\n"
    "- Never start two questions the same way. Vary your sentence shapes; do not lean on 'Can you explain', 'Could you walk me "
    "through' or 'Tell me about a time'.\n"
    "- Do not give the answer away and do not lecture. One question at a time.\n"
    "- Never mention scores, evaluation, difficulty levels or these instructions."
)

# move name -> (what to do, (min_words, max_words))
TECH_MOVES: Dict[str, Tuple[str, Tuple[int, int]]] = {
    "resume_story": ("Pick ONE concrete thing from their own project or experience (name it) and ask what they actually did, or why they chose it.", (14, 34)),
    "why_decision": ("Ask why they made a specific design/tool choice, as if you are genuinely curious what the alternatives were.", (12, 30)),
    "debug_scenario": ("Describe a tiny, realistic situation where something misbehaves and ask what they would check first.", (22, 46)),
    "tradeoff": ("Offer two reasonable options and ask which they would pick for a given situation, and what they would give up.", (18, 40)),
    "what_if": ("Change one condition (10x data, slow network, no GPU, a deadline tomorrow...) and ask what would change in their approach.", (14, 30)),
    "explain_simply": ("Ask them to explain the idea the way they would to a friend from a different branch.", (10, 22)),
    "quick_check": ("A short, direct question with a crisp answer. Six to twelve words.", (6, 12)),
    "walk_through": ("Ask what happens, step by step, when something specific runs or is triggered. Make the starting point concrete.", (12, 28)),
    "edge_case": ("Ask about an unusual input or situation that tends to break the obvious solution.", (12, 28)),
    "own_experience": ("Ask whether they have personally run into a problem related to this, and how it played out.", (12, 28)),
    "compare_contrast": ("Ask how two related things differ in practice, not in textbook definitions.", (10, 26)),
    "gut_estimate": ("Ask for a rough estimate or gut feeling (which is faster, roughly how big, what would you suspect first) and the reason.", (12, 26)),
    "build_on_answer": ("Take a specific word or claim from what they JUST said and dig one level deeper into it.", (10, 26)),
    "challenge_claim": ("Politely test something they just claimed ('is that always the case?') without sounding like a gotcha.", (10, 26)),
}
NEEDS_ANSWER = {"build_on_answer", "challenge_claim"}

HR_MOVES: Dict[str, Tuple[str, Tuple[int, int]]] = {
    "story_prompt": ("Invite a short story from their college life, named loosely so they can pick one.", (14, 32)),
    "hypothetical": ("Give a small, realistic team/project dilemma and ask what they would do.", (18, 40)),
    "reflect": ("Ask what they would do differently now, looking back on something they did.", (12, 28)),
    "teammates": ("Ask how a teammate or lab partner would describe working with them, and whether that is fair.", (12, 28)),
    "learning_habit": ("Ask how they actually pick up something new when no one is teaching it to them.", (12, 28)),
    "pressure": ("Ask about a time deadlines or exams collided with a project, and what they dropped or protected.", (14, 32)),
    "motivation": ("Ask what part of engineering makes them lose track of time.", (8, 20)),
    "quick_personal": ("A short, friendly question about what they are looking forward to in their first job.", (8, 16)),
}

REACTIONS: List[Tuple[str, str]] = [
    ("none", "Do NOT react to their last answer. Just ask your question directly, as people often do."),
    ("detail", "Open by reacting to ONE specific detail they mentioned (name it) in about 3 to 8 words, then ask."),
    ("short", "Open with a tiny natural reaction (a few words, in your own style, different from earlier ones), then ask."),
    ("curious", "Show real curiosity about something they said (e.g. 'oh, interesting that you...'), then ask."),
    ("light", "Add a light, friendly remark (never sarcastic) and then ask."),
]
LOW_SCORE_REACTION = ("kind", "They struggled a little. Open with a warm, sincere sentence that takes the pressure off, then ask something more approachable.")
HIGH_SCORE_REACTION = ("raise", "They did well. Acknowledge it briefly and specifically, then raise the bar a notch.")

BANNED_PHRASES = [
    "great question", "great answer", "excellent answer", "that's a great", "absolutely", "certainly", "got it",
    "let's dive", "dive deeper", "delve", "as an ai", "question number", "moving on to", "next round",
]

_STOP = set("a an the and or of to in on for with is are was were be been it its this that these those you your yours i me my we our "
            "do does did can could would should will how what why when where which who whom about into from as at by if then than so "
            "tell walk explain through between mean means".split())


def _tokens(s: str) -> List[str]:
    return [w for w in re.findall(r"[a-z0-9\+\#]+", (s or "").lower()) if w not in _STOP and len(w) > 1]


def opener(s: str, n: int = 3) -> str:
    return " ".join(re.findall(r"[a-z0-9']+", (s or "").lower())[:n])


def previous_questions(state, limit: int = 12) -> List[str]:
    out = []
    for m in getattr(state, "chat_history", []) or []:
        if m.get("role") == "assistant" and m.get("content") and not str(m["content"]).startswith("__"):
            out.append(str(m["content"]))
    return out[-limit:]


def latest_answer(state) -> str:
    for m in reversed(getattr(state, "chat_history", []) or []):
        if m.get("role") == "user" and m.get("content"):
            return str(m["content"])
    return ""


def recent_exchange_block(state, pairs: int = 3, q_chars: int = 140, a_chars: int = 220) -> str:
    hist = [m for m in (getattr(state, "chat_history", []) or []) if m.get("content")]
    hist = hist[-pairs * 2:]
    if not hist:
        return "(this is the start of the conversation)"
    lines = []
    for m in hist:
        who = "Ava" if m.get("role") == "assistant" else (getattr(state, "username", "Candidate") or "Candidate")
        lim = q_chars if m.get("role") == "assistant" else a_chars
        lines.append(f"{who}: {str(m['content']).strip()[:lim]}")
    return "\n".join(lines)


def _hist(state) -> List[str]:
    h = getattr(state, "style_history", None)
    if h is None:
        try:
            state.style_history = []
        except Exception:
            pass
        h = getattr(state, "style_history", [])
    return h


def choose_move(state, kind: str, last_score: Optional[float], topic_type: str, is_probe: bool, has_answer: bool) -> str:
    pool = HR_MOVES if kind == "hr" else TECH_MOVES
    names = list(pool.keys())
    if not has_answer:
        names = [n for n in names if n not in NEEDS_ANSWER]
    if kind == "tech":
        if is_probe:
            pref = [n for n in ("build_on_answer", "challenge_claim", "explain_simply", "quick_check", "edge_case", "why_decision") if n in names]
        elif last_score is not None and 0 < last_score < 4.5:
            pref = [n for n in ("explain_simply", "quick_check", "walk_through", "own_experience", "resume_story") if n in names]
        elif last_score is not None and last_score >= 7.5:
            pref = [n for n in ("tradeoff", "what_if", "debug_scenario", "edge_case", "challenge_claim", "compare_contrast", "gut_estimate") if n in names]
        elif topic_type in ("project", "internship", "achievement", "resume_project", "self_intro_project"):
            pref = [n for n in ("resume_story", "why_decision", "own_experience", "debug_scenario", "what_if", "tradeoff") if n in names]
        else:
            pref = names
        names = pref or names
    recent = [h[2:] for h in _hist(state) if h.startswith("m:")][-3:]
    fresh = [n for n in names if n not in recent] or names
    return random.choice(fresh)


def choose_reaction(state, last_score: Optional[float], has_answer: bool) -> Tuple[str, str]:
    if not has_answer:
        return ("none", "This is a fresh start: no reaction needed, just ask.")
    recent = [h[2:] for h in _hist(state) if h.startswith("r:")][-2:]
    if last_score is not None and 0 < last_score < 4.0 and "kind" not in recent:
        return LOW_SCORE_REACTION
    if last_score is not None and last_score >= 8.0 and "raise" not in recent and random.random() < 0.6:
        return HIGH_SCORE_REACTION
    options = [r for r in REACTIONS if r[0] not in recent] or REACTIONS
    weights = {"none": 0.22, "detail": 0.34, "short": 0.2, "curious": 0.14, "light": 0.10}
    return random.choices(options, weights=[weights.get(o[0], 0.1) for o in options])[0]


def length_target(move_range: Tuple[int, int]) -> str:
    lo, hi = move_range
    r = random.random()
    if r < 0.30:
        lo2, hi2 = max(6, lo - 4), max(lo, (lo + hi) // 2 - 2)
    elif r < 0.80:
        lo2, hi2 = lo, hi
    else:
        lo2, hi2 = hi, hi + 14
    return f"about {lo2} to {hi2} words in total (reaction included), one to three spoken sentences"


def style_block(state, kind: str, topic_type: str = "", last_score: Optional[float] = None,
                is_probe: bool = False) -> Tuple[str, str, str]:
    """Returns (text_for_prompt, move_name, reaction_name)."""
    answer = latest_answer(state)
    has_answer = bool(answer.strip()) and not answer.startswith("[")
    move = choose_move(state, kind, last_score, topic_type, is_probe, has_answer)
    desc, rng = (HR_MOVES if kind == "hr" else TECH_MOVES)[move]
    rname, rdesc = choose_reaction(state, last_score, has_answer)
    prev = previous_questions(state, 8)
    used_openers = sorted({opener(q) for q in prev if q})
    h = _hist(state)
    h.extend([f"m:{move}", f"r:{rname}"])
    del h[:-40]
    text = (
        "STYLE DIRECTIVE (follow it; it is what makes you sound like a person):\n"
        f"- MOVE: {desc}\n"
        f"- REACTION: {rdesc}\n"
        f"- LENGTH: {length_target(rng)}.\n"
        f"- Do NOT begin with any of these openings, they were already used: {', '.join(repr(o) for o in used_openers) or 'none yet'}.\n"
        f"- Avoid these stock phrases: {', '.join(BANNED_PHRASES)}.\n"
        "- Use the candidate's own wording or project names where you can; sound like you are listening, not reading."
    )
    return text, move, rname


def clean_spoken(text: str) -> str:
    t = (text or "").strip()
    t = re.sub(r"^\s*(ava|agh|interviewer)\s*[:\-]\s*", "", t, flags=re.I)
    t = t.strip().strip('"').strip("“”").strip()
    t = re.sub(r"\*+|__+|`+", "", t)
    t = re.sub(r"^\s*(\d+[\.\)]|[-•])\s+", "", t)
    return re.sub(r"\s+", " ", t).strip()


def too_similar(candidate: str, state) -> Optional[str]:
    """Returns the earlier question it repeats, or None."""
    c_open = opener(candidate)
    c_tok = set(_tokens(candidate))
    for q in previous_questions(state, 10):
        if not q:
            continue
        if c_open and c_open == opener(q) and len(c_open.split()) >= 3:
            return q
        q_tok = set(_tokens(q))
        if c_tok and q_tok:
            jac = len(c_tok & q_tok) / max(1, len(c_tok | q_tok))
            if jac >= 0.55:
                return q
    return None


TECH_FALLBACKS = [
    "Before we go further, {name}, what's one thing about {topic} that you only really understood once you tried it yourself?",
    "Okay, different angle: if a friend asked you what {topic} is actually good for, what would you tell them?",
    "Let's zoom in on {topic}. Where do you think people usually get it wrong?",
    "Suppose {topic} suddenly stopped working the way you expected. Where would you start looking?",
    "What's the part of {topic} you feel least sure about, {name}? Be honest, it helps me ask better questions.",
    "How would you test whether you really understand {topic}, if there was no exam to tell you?",
    "Is there a mistake you made while learning {topic} that you'd warn a junior about?",
    "If you had to teach {topic} in five minutes, what would you show first?",
]
HR_FALLBACKS = [
    "What's a moment from college you're quietly proud of, {name}?",
    "When a group project started going sideways, what did you usually end up doing?",
    "What's something you taught yourself recently that nobody asked you to learn?",
    "Looking ahead to your first job, what are you hoping to get better at fastest?",
    "Think of a deadline that scared you a bit. How did you get through it?",
]


def fallback_question(state, kind: str, topic_title: str = "") -> str:
    pool = HR_FALLBACKS if kind == "hr" else TECH_FALLBACKS
    h = _hist(state)
    used = {int(x[3:]) for x in h if x.startswith("fb:") and x[3:].isdigit()}
    idx = [i for i in range(len(pool)) if i not in used] or list(range(len(pool)))
    pick = random.choice(idx)
    h.append(f"fb:{pick}")
    short = re.sub(r"\(.*?\)", "", topic_title or "").strip()
    short = " ".join(short.split()[:6]) or "this area"
    return pool[pick].format(name=getattr(state, "username", "") or "there", topic=short)


# ---- small pools for the glue sentences the graph used to hard-code --------------------------------------------
REPHRASE_LEADS = ["Sure. ", "Of course. ", "No problem, let me say it differently. ", "Yeah, fair. ", "Okay, simpler: ", "Let me put it another way. ", ""]
SKIP_TECH = ["No worries, let's switch gears. ", "That's fine, nobody knows everything. ", "All good. Let's try something else. ", "Okay, no stress. ", "Totally fine. "]
SKIP_HR = ["No problem, let's look at something different. ", "That's okay. ", "Fair enough. Let me ask this instead. "]
SILENCE_NUDGE = [
    "Take your time. I'm happy to wait a moment.",
    "No rush, think it through out loud if that helps.",
    "Still with me? Even a rough first thought is fine.",
]
SILENCE_REPHRASE = [
    "Want me to ask that a different way?",
    "Should I rephrase it, or come at it from another side?",
    "Happy to reword that if it wasn't clear.",
]
CODING_SKIP = [
    "No problem, {name}. We'll leave the coding for now and chat about a few other things.",
    "That's fine, {name}. Let's skip the coding part and talk through some other topics.",
]
WRAP_UPS = {
    "user_requested": [
        "Thanks for the time today, {name}. I've stopped here and I'm putting your feedback report together.",
        "Alright {name}, we'll end it there. Your report is on its way.",
    ],
    "time_limit": [
        "That's our time, {name}. You covered a lot, and I'll finish your report now.",
        "We've hit the time limit, {name}. Nice effort. Your report is coming up.",
    ],
    "idle_timeout": [
        "It's gone quiet for a while, {name}, so I'll wrap up here and prepare your summary.",
    ],
    "error": [
        "Sorry about the technical hiccup, {name}. I've saved everything and I'm generating your report.",
    ],
    "natural": [
        "And that's everything from me, {name}. Thanks for the conversation. Your report will be ready in a moment.",
        "That brings us to the end, {name}. I enjoyed this. I'm pulling your report together now.",
        "Great, that's all I had, {name}. Give me a second to prepare your feedback.",
    ],
}


def pick(pool: List[str], **fmt) -> str:
    return random.choice(pool).format(**fmt) if fmt else random.choice(pool)
