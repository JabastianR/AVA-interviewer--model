import re
import logging
from typing import Literal
from services.gemini_queue import gemini_queue, GeminiLane

logger = logging.getLogger(__name__)

ReplyIntent = Literal["normal", "skip", "wrong_topic", "repeat", "dont_know"]

EXACT_SKIP_PHRASES = {
    "skip", "skip question", "next question", "pass", "move on",
    "skip this", "next please", "i want to skip", "skip it", "next",
    "please skip", "can we skip", "can we skip this", "can i skip this",
    "i would like to skip", "skip to the next question",
    "got to next question", "go to next question", "move to next question",
    "go to the next question", "move to the next question", "go to next",
    "got to next", "move to next", "no", "no next", "no skip", "no move on",
    "no thanks", "no please move on", "no move to next", "no next question",
    "[candidate requested skip]"
}

EXACT_DONT_KNOW_PHRASES = {
    "i don't know", "i dont know", "dont know", "don't know", "no idea",
    "i have no idea", "i have no clue", "no clue", "not sure", "i am not sure",
    "i'm not sure", "idk", "haven't learned this", "havent learned this",
    "not familiar", "i am not familiar with this", "i'm not familiar with this"
}

EXACT_REPEAT_PHRASES = {
    "yes", "yeah", "yep", "yes please", "yes rephrase", "yes repeat",
    "repeat", "repeat question", "repeat the question", "can you repeat",
    "can you repeat the question", "could you repeat", "could you repeat that",
    "could you repeat the question", "please repeat", "please repeat the question",
    "repeat that", "say again", "say that again", "what was the question",
    "what was the question again", "pardon", "rephrase", "rephrase question",
    "rephrase the question", "rephrase it", "can you rephrase", "can you rephrase the question",
    "approach from another angle", "another angle", "different angle",
    "approach it from another angle", "different manner", "in a different manner",
    "another way", "different way", "once more", "tell me again"
}

EXACT_WRONG_TOPIC_PHRASES = {
    "i didn't do this", "i didnt do this", "not my project", "i don't know this project", "i dont know this project",
    "i haven't done this", "i havent done this", "wrong project", "this is not my project",
    "didn't work on this", "didnt work on this", "not on my resume", "wrong topic",
    "i haven't worked on this", "i havent worked on this", "not my skill", "never used this"
}

class IntentClassifier:
    """
    Fast pre-evaluation candidate reply intent classifier.
    Classifies input into:
      - 'normal': Standard answer evaluation and slot advancement
      - 'skip': Candidate explicitly requested skip
      - 'dont_know': Candidate stated they don't know the answer
      - 'repeat': Candidate requested repeating or rephrasing the question
      - 'wrong_topic': Candidate stated project/skill was incorrect
    """

    @staticmethod
    async def classify_intent(text: str, is_explicit_skip: bool = False) -> ReplyIntent:
        if is_explicit_skip:
            logger.info("🎯 Intent Classified: 'skip' (explicit UI button signal)")
            return "skip"

        if not text or not text.strip():
            return "normal"

        normalized = re.sub(r'[^a-z0-9\s]', ' ', text.lower()).strip()
        words = normalized.split()

        # 1. Exact or tight boundary match for skips (short utterances only)
        if len(words) <= 7:
            if normalized in EXACT_SKIP_PHRASES:
                logger.info(f"🎯 Intent Classified: 'skip' (matched exact phrase '{normalized}')")
                return "skip"
            for phrase in EXACT_SKIP_PHRASES:
                if normalized == phrase or normalized.startswith(f"{phrase} ") or normalized.endswith(f" {phrase}"):
                    logger.info(f"🎯 Intent Classified: 'skip' (matched boundary phrase '{phrase}')")
                    return "skip"

        # 2. Match for "don't know" / "no idea"
        if len(words) <= 8:
            if normalized in EXACT_DONT_KNOW_PHRASES:
                logger.info(f"🎯 Intent Classified: 'dont_know' (matched '{normalized}')")
                return "dont_know"
            for phrase in EXACT_DONT_KNOW_PHRASES:
                if phrase in normalized:
                    logger.info(f"🎯 Intent Classified: 'dont_know' (matched phrase '{phrase}')")
                    return "dont_know"

        # 3. Match for repeat / rephrase requests
        if len(words) <= 10:
            if normalized in EXACT_REPEAT_PHRASES:
                logger.info(f"🎯 Intent Classified: 'repeat' (matched '{normalized}')")
                return "repeat"
            for phrase in EXACT_REPEAT_PHRASES:
                if phrase in normalized:
                    logger.info(f"🎯 Intent Classified: 'repeat' (matched phrase '{phrase}')")
                    return "repeat"

        # 4. Exact or tight boundary match for wrong topic
        if len(words) <= 10:
            if normalized in EXACT_WRONG_TOPIC_PHRASES:
                logger.info(f"🎯 Intent Classified: 'wrong_topic' (matched exact phrase '{normalized}')")
                return "wrong_topic"
            for phrase in EXACT_WRONG_TOPIC_PHRASES:
                if phrase in normalized:
                    logger.info(f"🎯 Intent Classified: 'wrong_topic' (matched phrase '{phrase}')")
                    return "wrong_topic"

        # 3. LLM Classification for ambiguous short answers (< 15 words) with confidence guardrail
        if len(words) <= 12 and any(k in normalized for k in ["wrong", "didn't", "not my", "skip", "never", "pass"]):
            prompt = f"""
Candidate reply: "{text}"
Classify intent into EXACTLY ONE of:
- "skip": Candidate explicitly says they don't want to answer and want to skip this question.
- "wrong_topic": Candidate says this project or skill was not theirs / not on their resume.
- "normal": Candidate is attempting to answer or explaining a concept.

Return JSON with confidence (0.0 to 1.0):
{{"intent": "normal" | "skip" | "wrong_topic", "confidence": 0.95}}
"""
            try:
                result = await gemini_queue.generate_json(
                    prompt,
                    system_instruction="Candidate intent classifier with strict confidence scoring.",
                    lane=GeminiLane.INTERACTIVE
                )
                intent = result.get("intent", "normal").lower()
                confidence = float(result.get("confidence", 0.5))

                # Guardrail: Require >= 0.8 confidence to classify as non-normal
                if intent in ["skip", "wrong_topic"] and confidence >= 0.8:
                    logger.info(f"🎯 Intent Classified via LLM: '{intent}' (confidence: {confidence:.2f})")
                    return intent
                else:
                    logger.info(f"🎯 Intent Defaulted to 'normal' (intent: {intent}, confidence: {confidence:.2f})")
                    return "normal"
            except Exception as e:
                logger.warning(f"Intent LLM classification failed: {e}")

        return "normal"
