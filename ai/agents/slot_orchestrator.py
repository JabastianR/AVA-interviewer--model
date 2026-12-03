import logging
from typing import Tuple, List, Optional
from models.interview_state import InterviewSessionState, TopicUnit, AnswerEvaluation
from agents.topic_dedup import TopicDedupEngine, GENERIC_QUESTION_BANK

logger = logging.getLogger(__name__)

class SlotOrchestrator:
    """
    12-Slot Deterministic Sequence & Lookup Engine aligned with interview_state.py and graph.py:
      Slot 1:      Self-Introduction / Warm-up
      Slots 2–4:   3 Core Technical Topics from Resume & Self-Intro
      Slots 5–6:   2 Deep-Dive Follow-ups on weakest/interesting technical areas
      Slots 7–8:   2 CS Fundamentals & System Architecture questions
      Slot 9:      Coding Challenge
      Slots 10–12: 3 HR Behavioral Questions (A: Proudest work, B: Adaptive behavioral, C: Future vision)
      Slot 13+:    Wrap-Up / Audit Report Generation
    """

    @staticmethod
    def select_weakest_two_slots(state: InterviewSessionState, slots_to_check: List[int]) -> List[int]:
        """
        Calculates the 2 lowest-scoring slot indices from candidate slots for targeted follow-up.
        """
        slot_scores = []
        for s_idx in slots_to_check:
            eval_obj: Optional[AnswerEvaluation] = state.scores.get(s_idx)
            score = eval_obj.quality_score if eval_obj else 6.0
            slot_scores.append((score, s_idx))

        # Sort ascending by quality_score (weakest first)
        slot_scores.sort(key=lambda x: x[0])
        weakest = [s_idx for score, s_idx in slot_scores[:2]]
        logger.info(f"🎯 Target Follow-up Selector for slots {slots_to_check}: Weakest slots selected = {weakest}")
        return weakest

    @staticmethod
    def get_topic_for_slot(state: InterviewSessionState) -> Tuple[Optional[TopicUnit], str]:
        """
        Lookup active topic and source pool for current slot_index (1 to 12).
        Returns: (TopicUnit, source_str)
        """
        slot = state.slot_index

        # Slot 1: Open Self-Intro
        if slot == 1:
            return TopicUnit(id="s1", type="hr", title="Self Introduction", details="Candidate background & projects", status="asked"), "self_intro"

        # Slots 2–4: 3 Technical Topics from Self-Intro or Resume
        elif 2 <= slot <= 4:
            topic_idx = slot - 2  # 0, 1, 2
            if topic_idx < len(state.self_intro_topics):
                t = state.self_intro_topics[topic_idx]
                return t, "self_intro"
            elif (topic_idx - len(state.self_intro_topics)) < len(state.resume_topics):
                res_idx = topic_idx - len(state.self_intro_topics)
                t = state.resume_topics[res_idx]
                return t, "resume"
            else:
                gen_idx = topic_idx % len(GENERIC_QUESTION_BANK)
                return GENERIC_QUESTION_BANK[gen_idx], "generic"

        # Slots 5–6: Follow-ups on WEAKEST 2 from Slots 2–4
        elif slot in [5, 6]:
            target_slots = SlotOrchestrator.select_weakest_two_slots(state, [2, 3, 4])
            target_slot = target_slots[0] if slot == 5 else target_slots[1]
            parent_eval = state.scores.get(target_slot)
            parent_topic_title = parent_eval.topic_title if parent_eval else "Technical Core"
            
            t = TopicUnit(
                id=f"fu_slot_{target_slot}",
                type="skill",
                title=f"Follow-up: {parent_topic_title}",
                details=parent_eval.feedback if parent_eval else "",
                status="follow_up"
            )
            return t, "technical_followup"

        # Slots 7–8: CS Fundamentals & System Architecture
        elif 7 <= slot <= 8:
            rel_idx = slot - 7  # 0, 1
            available_resume = TopicDedupEngine.deduplicate_topics(state.resume_topics, state.used_topics)
            if rel_idx < len(available_resume):
                t = available_resume[rel_idx]
                return t, "resume"
            else:
                gen_idx = (rel_idx + 2) % len(GENERIC_QUESTION_BANK)
                return GENERIC_QUESTION_BANK[gen_idx], "generic"

        # Slot 9: Coding Challenge
        elif slot == 9:
            return TopicUnit(
                id="s9",
                type="skill",
                title=state.coding_challenge_title or "Coding Challenge",
                details=state.coding_challenge,
                status="asked"
            ), "coding"

        # Slots 10–12: 3 HR Behavioral Topics (A, B, C)
        elif 10 <= slot <= 12:
            hr_idx = slot - 10
            hr_title = state.hr_topics[hr_idx] if hr_idx < len(state.hr_topics) else "Professional Development"
            return TopicUnit(id=f"hr_{slot}", type="hr", title=hr_title, details="HR Behavioral Question", status="asked"), "hr"

        # Slot >= 13: Wrap-up / Completion
        return TopicUnit(id="wrap", type="hr", title="Wrap-Up", details="", status="covered"), "wrap_up"
