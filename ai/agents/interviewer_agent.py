"""
InterviewerAgent — Agent 1 (TechnicalAgent) + Agent 3 (HRAgent)
---------------------------------------------------------------
Agent 1: 8-Slot adaptive technical questioning (30-minute window, slots 1–8)
Agent 3: 3-Question STAR behavioral round (9-minute window, slots 10–12)
Persona: AGH — warm, sharp, human Senior Engineering Leader
"""
import logging
import random
from typing import Dict, Any, Tuple, Optional, List
from models.interview_state import InterviewSessionState, TopicUnit, AnswerEvaluation
from services.gemini_queue import gemini_queue, GeminiLane
from agents.pacing_engine import PacingEngine
from agents.department_profiles import (
    get_agh_system_modifier,
    get_gwen_system_modifier,
    get_department_profile,
    DEPT_QUESTION_SEEDS,
    DIFFICULTY_CURVES,
    should_run_coding_round,
    get_coding_language_and_difficulty,
    detect_department
)
from rag.concept_graph import concept_graph
from agents import human_voice as hv

logger = logging.getLogger(__name__)

# ── Interviewer persona (Ava) — see agents/human_voice.py for the full style rules ─────────────────
BASE_AGH_SYSTEM = hv.PERSONA

AGH_SYSTEM = BASE_AGH_SYSTEM
BASE_GWEN_SYSTEM = BASE_AGH_SYSTEM
GWEN_SYSTEM = BASE_AGH_SYSTEM

def get_agh_system(state: InterviewSessionState) -> str:
    """Combines base AGH persona with department-specific tone, focus, and personality notes."""
    dept = getattr(state, "department", None) or getattr(state, "domain", "CSE")
    modifier = get_agh_system_modifier(dept)
    personality = state.tech_summary.get("candidate_personality_signal", "") if state.tech_summary else ""
    personality_addon = f"\nCANDIDATE INTERACTION STYLE NOTE: {personality}" if personality else ""
    return f"{BASE_AGH_SYSTEM}\n\nDEPARTMENT-SPECIFIC PERSONA:\n{modifier}{personality_addon}"

get_gwen_system = get_agh_system


class InterviewerAgent:
    """
    Dynamic Question Engine:
    - Phase Constraints replacing rigid slot questions.
    - Active Priority Queue built from self-intro and resume intake.
    - Adaptive Follow-up Probing based on last_eval score & missing concepts.
    - Generates <control> metadata blocks parsed by graph orchestrator.
    """

    @staticmethod
    async def _agh_self_intro(state: InterviewSessionState) -> str:
        """Ava's opening: a natural hello that mentions something real from the resume when there is one."""
        name = state.username or "there"
        role = state.role or "Engineering Candidate"
        dept = getattr(state, "department", None) or getattr(state, "domain", "CSE")
        profile = get_department_profile(dept)
        branch_label = profile.get("label", dept)

        hook = ""
        try:
            projects = [p for p in (getattr(state.profile, "projects", None) or []) if getattr(p, "name", "")]
            if projects:
                hook = f"Their resume lists a project called '{projects[0].name}'. You may mention that you saw it, but only if it feels natural."
        except Exception:
            pass
        flavour = random.choice([
            "Start with a relaxed hello and a small human touch (how the day is going, or that you're glad they made time).",
            "Start by introducing yourself in a few words, then put them at ease.",
            "Start casually, as if you've just joined a call with a junior colleague.",
        ])
        ask = random.choice([
            "Ask them to tell you a bit about themselves and what they have been building or learning lately.",
            "Ask what they're most excited to talk about today.",
            "Ask them to start wherever they like: background, a project, anything they're proud of.",
        ])
        prompt = f"""
Candidate name: {name}. Applying for: {role} ({branch_label}).
{hook}
You are Ava, about to begin a friendly one-to-one mock interview. {flavour}
{ask}
Keep it to two or three short spoken sentences. Do not list what the interview will contain.
"""
        try:
            greeting = await gemini_queue.generate_content(
                prompt,
                system_instruction=get_agh_system(state),
                temperature=0.95,
                max_tokens=140,
                lane=GeminiLane.INTERACTIVE
            )
            greeting = hv.clean_spoken(greeting or "")
            if greeting:
                return greeting
        except Exception as e:
            logger.warning(f"Error generating dynamic self-intro greeting: {e}")

        return random.choice([
            f"Hey {name}, good to meet you. I'm Ava. Tell me a little about yourself and what you've been working on lately.",
            f"Hi {name}! I'm Ava, I'll be chatting with you today. Why don't you start by telling me about yourself?",
            f"Hello {name}, thanks for making the time. Where would you like to start: your background, or a project you're proud of?",
        ])

    _gwen_self_intro = _agh_self_intro

    @staticmethod
    def _ensure_priority_queue(state: InterviewSessionState) -> List[TopicUnit]:
        """Ensures the dynamic coverage queue is populated and sorted by priority."""
        if not state.coverage_queue:
            queue: List[TopicUnit] = []
            dept = getattr(state, "department", None) or getattr(state, "domain", "CSE")
            dept_profile = get_department_profile(dept)
            core_topics = dept_profile.get("core_topics", ["Engineering Fundamentals", "System Architecture"])
            seeds = DEPT_QUESTION_SEEDS.get(dept, DEPT_QUESTION_SEEDS.get("CSE", {}))
            
            # 1. High Priority: Projects from Self-Intro and Resume
            for proj in state.self_intro_topics:
                queue.append(TopicUnit(
                    id=proj.id or "proj_intro",
                    type="project",
                    title=proj.title,
                    details=proj.details,
                    priority=1,
                    status="pending"
                ))

            if state.profile and state.profile.projects:
                for idx, p in enumerate(state.profile.projects):
                    if not any(t.title.lower() == p.name.lower() for t in queue):
                        queue.append(TopicUnit(
                            id=f"proj_res_{idx}",
                            type="project",
                            title=p.name,
                            details=", ".join(p.stack) if p.stack else p.description or "",
                            priority=1,
                            status="pending"
                        ))

            # 2. Medium Priority: Department-Specific Core Concepts & Practical Problem Solving
            for idx, ct in enumerate(core_topics[:3]):
                seed_questions = seeds.get("core", [])
                seed_detail = seed_questions[idx] if idx < len(seed_questions) else f"Core principles and applications in {ct}"
                queue.append(TopicUnit(
                    id=f"core_{dept.lower()}_{idx}",
                    type="cs_fundamental",
                    title=ct,
                    details=seed_detail,
                    priority=2,
                    status="pending"
                ))

            # 3. Fallback Skills
            if state.profile and state.profile.skills:
                for s in state.profile.skills[:3]:
                    if not any(s.lower() in t.title.lower() for t in queue):
                        queue.append(TopicUnit(
                            id=f"skill_{s[:6].lower()}",
                            type="skill",
                            title=f"Core Concepts in {s}",
                            details="",
                            priority=3,
                            status="pending"
                        ))

            state.coverage_queue = queue

        return state.coverage_queue

    @staticmethod
    async def generate_next_question(state: InterviewSessionState) -> Tuple[str, str, InterviewSessionState]:
        """
        Dynamic adaptive question generator applying Phase Constraints and Priority Queue.
        Returns: (question_text, question_type, updated_state)
        """
        # ── INTRO Phase ─────────────────────────────────────────────────────────
        if state.phase in ["INIT", "INTRO", "COVERAGE_SETUP"] and not state.intro_completed:
            if state.current_question:
                return state.current_question, state.current_question_type or "self_intro", state
            agh_intro = await InterviewerAgent._agh_self_intro(state)
            state.phase = "INTRO"
            state.current_question = agh_intro
            state.current_question_type = "self_intro"
            state.question_count = 0
            return agh_intro, "self_intro", state

        # Promote INTRO → TECHNICAL after intro completed
        if state.phase in ["INTRO", "COVERAGE_SETUP"] and state.intro_completed:
            state.phase = "TECHNICAL"

        # Inject live time context
        time_tag = PacingEngine.get_time_tag(state)
        state.time_tag = time_tag
        phase_remaining = PacingEngine.phase_remaining_minutes(state)

        # ── TECHNICAL Phase (Dynamic Priority Queue & Adaptive Probing) ────────
        if state.phase == "TECHNICAL":
            # Budget check: Transition to CODING when limit reached or time is RED
            if state.question_count >= state.max_technical_questions or time_tag == "[TIME: RED]" or phase_remaining <= 3.0:
                state.phase = "CODING"
                logger.info("Transitioning TECHNICAL → CODING phase (budget / time limit reached).")
                return "__CODING_PHASE__", "coding_transition", state

            # Ensure dynamic queue is populated
            InterviewerAgent._ensure_priority_queue(state)

            last_eval: Optional[AnswerEvaluation] = state.evaluations[-1] if state.evaluations else None
            last_score = last_eval.quality_score if last_eval else 7.0
            needs_probe = bool(last_eval.needs_followup) if last_eval else False

            # Adaptive Probing Check: ONLY trigger if candidate gave a real attempt (score > 0.0) that needs follow-up, NOT on silence/0.0
            is_probing_turn = False
            active_topic: Optional[TopicUnit] = state.current_slot_topic

            if needs_probe and last_score > 0.0 and state.probing_count < 1 and active_topic and getattr(state, 'last_transcript_status', 'ok') == "ok":
                is_probing_turn = True
                state.probing_count += 1
                active_topic.status = "probing"
                logger.info(f"🎯 Adaptive Probe Triggered on Topic: '{active_topic.title}' (Score: {last_score}/10)")
            else:
                # Reset probing count and pop next pending priority topic
                state.probing_count = 0
                if active_topic and active_topic.status in ["asked", "probing"]:
                    active_topic.status = "covered"

                pending_topics = [t for t in state.coverage_queue if t.status == "pending"]
                if pending_topics:
                    # Sort by priority (1=High, 2=Medium, 3=Low)
                    pending_topics.sort(key=lambda x: x.priority)
                    active_topic = pending_topics[0]
                    active_topic.status = "asked"
                else:
                    active_topic = TopicUnit(
                        id=f"dyn_tech_{state.question_count}",
                        type="cs_fundamental",
                        title="Engineering Best Practices & Scalability",
                        details="Practical problem solving",
                        priority=2,
                        status="asked"
                    )

                state.current_slot_topic = active_topic

            # Generate dynamic question using Gemini with control signals
            raw_response = await InterviewerAgent._generate_dynamic_turn_content(
                state=state,
                topic=active_topic,
                is_probe=is_probing_turn,
                last_eval=last_eval,
                phase_remaining=phase_remaining
            )

            # Parse <control> block and separate spoken text
            control_data, clean_question = InterviewerAgent._extract_control_block(raw_response)
            state.last_control_signal = control_data
            state.current_question = clean_question
            state.current_question_type = "technical"
            state.question_count += 1

            return clean_question, "technical", state

        # ── CODING Phase ─────────────────────────────────────────────────────────
        elif state.phase == "CODING":
            from agents.coding_agent import CodingAgent
            if not state.coding_challenge:
                await InterviewerAgent.generate_tech_summary(state)
                return await CodingAgent.generate_coding_challenge(state)
            return state.current_question, state.current_question_type or "coding_challenge", state

        # ── HR Phase ─────────────────────────────────────────────────────────────
        elif state.phase == "HR":
            return await InterviewerAgent._generate_hr_question(state, "")

        # ── Fallthrough ───────────────────────────────────────────────────────────
        else:
            state.phase = "COMPLETED"
            return (
                hv.pick(hv.WRAP_UPS["natural"], name=state.username or "there"),
                "completed",
                state,
            )

    @staticmethod
    def _extract_control_block(text: str) -> Tuple[Dict[str, Any], str]:
        """Extracts JSON metadata from <control>...</control> and returns (control_dict, clean_spoken_text)."""
        import json as _json
        import re as _re

        control_data = {}
        clean_text = text.strip()

        match = _re.search(r'<control>(.*?)</control>', clean_text, _re.DOTALL | _re.IGNORECASE)
        if match:
            raw_json = match.group(1).strip()
            try:
                control_data = _json.loads(raw_json)
            except Exception:
                pass
            clean_text = _re.sub(r'<control>.*?</control>', '', clean_text, flags=_re.DOTALL | _re.IGNORECASE).strip()

        return control_data, clean_text

    @staticmethod
    async def _generate_dynamic_turn_content(
        state: InterviewSessionState,
        topic: TopicUnit,
        is_probe: bool,
        last_eval: Optional[AnswerEvaluation],
        phase_remaining: float,
    ) -> str:
        """Builds the next spoken question: real conversation context + a rotating question move + anti-repetition."""
        # FIX: use what the candidate JUST said (chat_history). `last_eval` belongs to the previous turn because scoring
        # runs in the background, so reacting to it made Ava comment on the wrong answer.
        last_answer = hv.latest_answer(state)
        last_feedback = last_eval.feedback if last_eval else ""
        last_score = last_eval.quality_score if last_eval else None
        dept = getattr(state, "department", None) or getattr(state, "domain", "CSE")
        dept_profile = get_department_profile(dept)
        curve = DIFFICULTY_CURVES.get(dept, {"start": "easy", "escalate_at": 6.5, "max": "medium"})
        seeds = DEPT_QUESTION_SEEDS.get(dept, DEPT_QUESTION_SEEDS.get("CSE", {}))
        core_questions = seeds.get("core", [])

        asked = hv.previous_questions(state, 10)
        asked_block = "\n".join(f"- {q[:130]}" for q in asked) if asked else "- (nothing yet)"

        cumulative = state.cumulative_tech_score
        if cumulative >= curve.get("escalate_at", 6.5) and state.question_count >= 2:
            current_difficulty = curve.get("max", "medium")
            difficulty_instruction = f"They are doing well. Go a level deeper: mechanisms, trade-offs, real constraints."
        elif cumulative < 4.0 and state.question_count >= 2:
            current_difficulty = "easy"
            difficulty_instruction = "They need support. Stay with fundamentals and be encouraging."
        else:
            current_difficulty = curve.get("start", "easy")
            difficulty_instruction = f"Normal {current_difficulty} level for an entry-level {dept} candidate."

        # Concept graph: kept for telemetry and as optional inspiration
        visited_nodes = set(state.graph_path_traversed or [])
        blueprint = concept_graph.generate_graph_question_blueprint(
            candidate_name=state.username or "Candidate",
            role=state.role or "Software Engineer",
            active_topic_title=topic.title,
            last_answer=last_answer,
            last_score=last_score if last_score is not None else 7.0,
            visited_nodes=visited_nodes
        )
        blueprint_node_id = blueprint.get("node_id")
        if blueprint_node_id:
            state.graph_current_node = blueprint_node_id
            if blueprint_node_id not in state.graph_path_traversed:
                state.graph_path_traversed.append(blueprint_node_id)
            state.graph_depth_level = blueprint.get("depth_level", 1)
        state.graph_active_archetype = blueprint.get("archetype", "MECHANISM_PROBE")
        if last_eval and last_score is not None:
            if last_score >= 7.0 and state.graph_current_node and state.graph_current_node not in state.graph_nodes_mastered:
                state.graph_nodes_mastered.append(state.graph_current_node)
            elif 0.0 < last_score < 4.5 and state.graph_current_node and state.graph_current_node not in state.graph_nodes_struggled:
                state.graph_nodes_struggled.append(state.graph_current_node)

        style_text, move, reaction = hv.style_block(
            state, "tech", topic_type=str(getattr(topic, "type", "")), last_score=last_score, is_probe=is_probe
        )
        seed = ""
        if topic.details and "?" in topic.details:
            seed = f'Seed idea (reword it completely in your own voice, change the angle if it was already covered): "{topic.details}"\n'
        examples = "\n".join(core_questions[:2]) if core_questions else ""
        dept_line = (
            f"Discipline: {dept_profile.get('label', dept)}. Core subjects: {', '.join(dept_profile.get('core_topics', [])[:4])}. "
            f"Do not ask coding questions to a non-software student unless the topic is about programming."
        )
        probe_line = (
            f'This is a FOLLOW-UP: their last answer left a gap ("{last_feedback[:140]}"). Stay on "{topic.title}" and go after that gap, kindly.'
            if is_probe else f'This is a NEW topic: "{topic.title}".'
        )

        prompt = f"""
CANDIDATE: {state.username} | {dept_profile.get('label', dept)} | applying for {state.role}
{probe_line}
TOPIC DETAILS: {topic.details}
{seed}
CONVERSATION SO FAR (latest last):
{hv.recent_exchange_block(state)}

QUESTIONS ALREADY ASKED (do not repeat the idea or the wording):
{asked_block}

DIFFICULTY: {difficulty_instruction}
CONTEXT: {dept_line}
OPTIONAL INSPIRATION (ignore if it would make you sound scripted): mechanism = {blueprint.get('mechanism')}; real-world constraint = {blueprint.get('scenario_constraint')}.
{('Branch style examples (do not copy): ' + examples) if examples else ''}

{style_text}

OUTPUT FORMAT, exactly:
<control>
{{"action": "{'probe' if is_probe else 'new_topic'}", "topic_id": "{topic.id}", "depth": "{current_difficulty}", "graph_archetype": "{blueprint.get('archetype', 'MECHANISM_PROBE')}", "graph_node": "{blueprint.get('node_id', '')}", "move": "{move}", "advance_phase": false}}
</control>
<what you say out loud, nothing else>
"""
        async def _ask(extra: str = "") -> str:
            try:
                r = await gemini_queue.generate_content(
                    prompt + extra,
                    system_instruction=get_agh_system(state),
                    temperature=0.95,
                    max_tokens=320,
                    use_cache=False,
                    lane=GeminiLane.INTERACTIVE
                )
                return r or ""
            except Exception as err:
                logger.warning(f"Gemini call error in dynamic turn generation: {err}")
                return ""

        raw = await _ask()
        ctrl, spoken = InterviewerAgent._extract_control_block(raw) if raw else ({}, "")
        spoken = hv.clean_spoken(spoken)
        clash = hv.too_similar(spoken, state) if spoken else None
        if clash:
            logger.info(f"Anti-repeat: regenerating, too close to an earlier question: {clash[:60]!r}")
            raw = await _ask(
                f'\n\nYour draft was too close to an earlier question ("{clash[:100]}"). '
                "Write a completely different question: different idea, different opening words, different sentence shape."
            )
            ctrl, spoken = InterviewerAgent._extract_control_block(raw) if raw else ({}, "")
            spoken = hv.clean_spoken(spoken)
            if spoken and hv.too_similar(spoken, state):
                spoken = ""
        if not spoken:
            spoken = hv.fallback_question(state, "tech", topic.title)
            ctrl = {"action": "fallback"}
        import json as _json
        return f"<control>{_json.dumps(ctrl)}</control>\n{spoken}"

    # ── Extract topics from self-intro (no resume path) ──────────────────────────
    @staticmethod
    async def _extract_topics_from_intro(self_intro: str, role: str, dept: str = "CSE") -> list:
        import uuid as _uuid
        prompt = f"""
Candidate intro: "{self_intro}"
Extract top 3 projects/skills as:
---
TYPE: project
TITLE: name
DETAILS: detail
---
"""
        raw = await gemini_queue.generate_content(
            prompt,
            system_instruction="Extract projects/skills cleanly.",
            temperature=0.2,
        )

        topics = []
        blocks = [b.strip() for b in raw.split("---") if b.strip()]
        for block in blocks:
            lines = {l.split(":", 1)[0].strip().lower(): l.split(":", 1)[1].strip()
                     for l in block.splitlines() if ":" in l}
            t_type = lines.get("type", "project").lower()
            title = lines.get("title", "")
            details = lines.get("details", "")
            if title:
                topics.append(TopicUnit(
                    id=str(_uuid.uuid4())[:8],
                    type="project" if "project" in t_type else "skill",
                    title=title,
                    details=details,
                    status="pending",
                ))

        if not topics:
            dept_profile = get_department_profile(dept)
            seeds = DEPT_QUESTION_SEEDS.get(dept, DEPT_QUESTION_SEEDS.get("CSE", {}))
            warm_ups = seeds.get("warm_up", [])
            core = seeds.get("core", [])
            core_topics = dept_profile.get("core_topics", ["Engineering Fundamentals", "System Analysis"])

            topics = [
                TopicUnit(
                    id="t1",
                    type="project",
                    title=f"{dept} Capstone / Coursework Build",
                    details=warm_ups[0] if warm_ups else "Final year engineering project",
                    status="pending"
                ),
                TopicUnit(
                    id="t2",
                    type="cs_fundamental",
                    title=core_topics[0] if core_topics else "Engineering Core",
                    details=core[0] if core else "",
                    status="pending"
                ),
                TopicUnit(
                    id="t3",
                    type="cs_fundamental",
                    title=core_topics[1] if len(core_topics) > 1 else "Technical Problem Solving",
                    details=core[1] if len(core) > 1 else "",
                    status="pending"
                ),
            ]
        logger.info(f"Extracted {len(topics)} topics from self-intro for department {dept}.")
        return topics

    # ── Agent 1 → Agent 2/3 Technical Summary Handoff ─────────────────────────
    @staticmethod
    async def generate_tech_summary(state: InterviewSessionState) -> Dict[str, Any]:
        """
        Agent 1 (TechnicalAgent) creates handoff metadata for Agent 2 (CodingAgent) and Agent 3 (HRAgent).
        Outputs: strong_areas, weak_areas, recommended_coding_language,
                 difficulty_reached, flag_for_hr, flag_for_coding, candidate_personality_signal
        """
        if state.tech_summary and "difficulty_reached" in state.tech_summary and state.tech_summary.get("strong_areas"):
            return state.tech_summary

        qa_lines = []
        for s_idx, score_obj in state.scores.items():
            qa_lines.append(f"Q: {score_obj.question}\nA: {score_obj.answer}\nScore: {score_obj.quality_score}/10")
        for slot_score in state.tech_slot_scores:
            if "question_asked" in slot_score:
                qa_lines.append(f"Slot {slot_score.get('slot', '?')}: Score={slot_score.get('slot_score', 0)}/10. Notes: {slot_score.get('notes_for_report', '')}")

        qa_log_str = "\n".join(qa_lines)
        cumulative = state.cumulative_tech_score
        difficulty = "advanced" if cumulative >= 7.5 else ("medium" if cumulative >= 5.0 else "consolidating")

        coding_lang, coding_diff = get_coding_language_and_difficulty(state.department)
        has_coding = should_run_coding_round(state.department)

        # Detect candidate communication style / personality signal
        total_evals = len(state.evaluations)
        valid_answers = [e.answer for e in state.evaluations if e.answer and not e.answer.startswith("[")]
        avg_answer_length = (sum(len(ans.split()) for ans in valid_answers) / max(len(valid_answers), 1)) if valid_answers else 0
        skipped_ratio = state.skipped_topics_count / max(state.question_count, 1)

        if skipped_ratio > 0.3:
            personality_signal = "Candidate was hesitant or skipped questions — needs encouraging warmth and positive reinforcement."
        elif avg_answer_length < 20 and len(valid_answers) > 2:
            personality_signal = "Candidate gives very concise answers — ask open-ended questions and explicitly invite them to elaborate."
        elif avg_answer_length > 80:
            personality_signal = "Candidate is articulate and descriptive — engage as an intellectual peer and keep conversations focused."
        elif cumulative >= 7.0:
            personality_signal = "Candidate is technically sharp and confident — engage in deeper technical and problem-solving dialogue."
        else:
            personality_signal = "Candidate is sincere and attentive — maintain a supportive, patient, and conversational tone."

        summary_prompt = f"""
Candidate: {state.username} | Department: {state.department} | Role: {state.role}
Coding Enabled: {has_coding}
{f'Coding Language: {coding_lang} | Target Difficulty: {coding_diff}' if has_coding else 'Note: No live coding round for this non-software branch.'}
Cumulative Tech Score: {cumulative}/10 | Difficulty Reached: {difficulty}

Technical Q&A Log:
{qa_log_str}

Produce a compact JSON handoff summary for CodingAgent & HRAgent:
{{
  "strong_areas": ["branch-specific strong concepts"],
  "weak_areas": ["branch-specific weak areas"],
  "recommended_coding_language": "{coding_lang if has_coding else 'none'}",
  "difficulty_reached": "{difficulty}",
  "flag_for_hr": "branch-appropriate behavioral probe regarding learning mindset or project collaboration",
  "flag_for_coding": "{f'suggest a {coding_diff} logic task in {coding_lang} targeting weak areas' if has_coding else 'no coding round'}"
}}
"""
        try:
            summary = await gemini_queue.generate_json(
                summary_prompt,
                system_instruction=f"You are TechnicalAgent analyzing engineering competence for {state.department} candidate handoff. Be specific and evidence-based."
            )
            summary["difficulty_reached"] = difficulty
            summary["candidate_personality_signal"] = personality_signal
            state.tech_summary = summary or {}
            return state.tech_summary
        except Exception:
            state.tech_summary = {
                "strong_areas": [f"{state.department} Engineering Core", "Project Architecture"],
                "weak_areas": ["Edge Case Analysis"],
                "recommended_coding_language": coding_lang if has_coding else "none",
                "difficulty_reached": difficulty,
                "flag_for_hr": "Candidate showed positive enthusiasm in technical explanations.",
                "flag_for_coding": f"Assign a problem exercising core {state.department} domain logic." if has_coding else "no coding round",
                "candidate_personality_signal": personality_signal
            }
            return state.tech_summary

    # ── Agent 3: HR Behavioral Question Generator ──────────────────────────────
    @staticmethod
    async def _generate_hr_question(
        state: InterviewSessionState, last_answer: str = ""
    ) -> Tuple[str, str, InterviewSessionState]:
        """
        3-Question STAR behavioral round tailored for Engineering College Freshers:
        Question A (always):  Proudest college project or engineering build
        Question B (adaptive): Teamwork, overcoming difficulties, or flag_for_hr
        Question C (always):  Learning vision & engineering curiosity (uses department seeds)
        """
        time_tag = PacingEngine.get_time_tag(state)

        # HR round complete → move to evaluation
        if state.current_hr_index >= state.max_hr_questions:
            state.phase = "EVALUATION"
            closing = hv.pick(hv.WRAP_UPS["natural"], name=state.username or "there")
            state.current_question = closing
            state.current_question_type = "evaluation"
            return closing, "evaluation", state

        hr_index = state.current_hr_index
        flag_for_hr = state.tech_summary.get("flag_for_hr", "")
        last_eval: Optional[AnswerEvaluation] = state.evaluations[-1] if state.evaluations else None
        last_answer = last_eval.answer if last_eval else ""

        dept = getattr(state, "department", None) or getattr(state, "domain", "CSE")
        seeds = DEPT_QUESTION_SEEDS.get(dept, DEPT_QUESTION_SEEDS.get("CSE", {}))
        sit_and_chat = seeds.get("sit_and_chat", [])

        # Context-aware behavioral focus
        if hr_index == 0:
            focus_theme = "a college project, capstone build, or lab experiment they genuinely enjoyed and what made it exciting"
        elif hr_index == 1:
            if flag_for_hr:
                focus_theme = f"handling challenging engineering problems, project hurdles, or teamwork (context note: {flag_for_hr})"
            else:
                focus_theme = "collaborating in an academic team, handling differing opinions on technical approach, or meeting project deadlines"
        else:
            focus_theme = sit_and_chat[-1] if sit_and_chat else f"what engineering concepts or industry specializations in {dept} they are most eager to master"

        last_score = last_eval.quality_score if last_eval else None
        style_text, _move, _reaction = hv.style_block(state, "hr", last_score=last_score)
        asked_block = "\n".join(f"- {q[:130]}" for q in hv.previous_questions(state, 10)) or "- (nothing yet)"

        prompt = f"""
CANDIDATE: {state.username} | {state.department} | applying for {state.role}
THEME TO EXPLORE (a direction, not a script): {focus_theme}

CONVERSATION SO FAR (latest last):
{hv.recent_exchange_block(state)}

QUESTIONS ALREADY ASKED (do not repeat the idea or the wording):
{asked_block}

WHO THEY ARE: a final-year or recent engineering graduate with no corporate job. Everything must be answerable from college
projects, labs, hackathons, clubs, internships or self-learning. Never say 'previous job' or 'last workplace'.
This is a relaxed human conversation, not an HR form: avoid 'Tell me about a time when...' and never announce a section.

{style_text}

Say only the question (with your small reaction if the directive asks for one).
"""
        async def _ask(extra: str = "") -> str:
            try:
                r = await gemini_queue.generate_content(
                    prompt + extra,
                    system_instruction=get_agh_system(state),
                    temperature=0.95,
                    max_tokens=220,
                    use_cache=False,
                    lane=GeminiLane.INTERACTIVE
                )
                return hv.clean_spoken(r or "")
            except Exception as err:
                logger.warning(f"Gemini call error in HR question generation: {err}")
                return ""

        question_text = await _ask()
        if question_text:
            clash = hv.too_similar(question_text, state)
            if clash:
                question_text = await _ask(
                    f'\n\nYour draft was too close to an earlier question ("{clash[:100]}"). Ask something genuinely different, with different opening words.'
                )
                if question_text and hv.too_similar(question_text, state):
                    question_text = ""
        if not question_text:
            if hr_index == 2 and sit_and_chat:
                question_text = random.choice(sit_and_chat)
            else:
                question_text = hv.fallback_question(state, "hr")

        state.current_hr_index += 1
        state.question_count += 1
        state.current_question = question_text
        state.current_question_type = "hr_behavioral"
        return question_text, "hr_behavioral", state

    # ── Wrap-Up Closing Line ──────────────────────────────────────────────────
    @staticmethod
    async def generate_wrap_up(state: InterviewSessionState) -> str:
        """Closing line, varied, matched to why the interview ended."""
        reason = state.end_reason or "natural"
        pool = hv.WRAP_UPS.get(reason, hv.WRAP_UPS["natural"])
        return hv.pick(pool, name=state.username or "there")
