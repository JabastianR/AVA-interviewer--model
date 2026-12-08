"""
FeedbackAgent — Agent 4 (ReportAgent)
--------------------------------------
Synthesizes all interview data into a final Placement Audit Report.

Scoring Formula:
  Tech Average   = mean(tech_slot_scores[slots 1–8].slot_score)   → 0–10
  Coding Average = mean(code_quality, alg_quality, comm_score)     → 0–10
  HR Average     = mean(hr_slot_scores[Q_A, Q_B, Q_C].question_score) → 0–10
  FPS = (0.45 × Tech) + (0.35 × Coding) + (0.20 × HR)

Verdict Bands:
  FPS ≥ 8.5 → Strong Hire
  FPS 7.0–8.4 → Hire
  FPS 5.5–6.9 → Leaning Hire
  FPS < 5.5 → Needs Improvement
"""
import logging
from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional
from models.interview_state import InterviewSessionState, AnswerEvaluation
from services.gemini_queue import gemini_queue, GeminiLane

from agents.department_profiles import (
    calculate_fps,
    get_fresher_verdict,
    get_department_profile,
    should_run_coding_round
)

logger = logging.getLogger(__name__)


class FeedbackAgent:
    """
    Agent 4: Compiles final Placement Audit Report from all agent outputs.
    Department-aware FPS calibration and evidence-backed Gemini narrative for campus freshers.
    """

    @staticmethod
    async def generate_report(state: InterviewSessionState) -> Dict[str, Any]:
        try:                                    # include the candidate's LAST answer, which may still be being scored
            from agents.graph import drain_pending_evals
            await drain_pending_evals(getattr(state, "session_id", None), state)
        except Exception as _e:
            logger.debug(f"drain_pending_evals skipped: {_e}")
        scores = state.scores
        evals = state.evaluations
        dept = getattr(state, "department", None) or getattr(state, "domain", "CSE")
        dept_profile = get_department_profile(dept)
        has_coding = should_run_coding_round(dept)

        # ── 1. Dynamic Score Aggregation (Role-Based vs Resume-Based) ─────────
        # Identify valid verbal/code responses
        valid_evals = [
            e for e in evals
            if e.answer and not e.answer.startswith("[") and len(e.answer.strip()) > 3 and (e.quality_score or 0) > 0.0
        ]
        has_real_answers = (len(valid_evals) > 0) or (state.candidate_code and len(state.candidate_code.strip()) > 10)

        # Dynamically partition technical evaluations based on topic metadata
        resume_tech_evals = []
        role_tech_evals = []
        all_tech_evals = []

        for s_idx, e in scores.items():
            tid = (e.topic_id or "").lower()
            ttitle = (e.topic_title or "").lower()
            is_hr = s_idx >= 10 or "hr" in tid or "behavioral" in ttitle
            is_coding = s_idx == 9 or "coding" in tid or "challenge" in ttitle

            if not is_hr and not is_coding and e.quality_score is not None:
                all_tech_evals.append(e)
                if any(k in tid or k in ttitle for k in ["proj", "resume", "intro", "internship", "project"]):
                    resume_tech_evals.append(e)
                else:
                    role_tech_evals.append(e)

        resume_tech_avg = round(sum(e.quality_score for e in resume_tech_evals) / len(resume_tech_evals), 2) if resume_tech_evals else (
            round(sum(e.quality_score for e in all_tech_evals[:2]) / len(all_tech_evals[:2]), 2) if all_tech_evals else 0.0
        )
        role_tech_avg = round(sum(e.quality_score for e in role_tech_evals) / len(role_tech_evals), 2) if role_tech_evals else (
            round(sum(e.quality_score for e in all_tech_evals[2:]) / len(all_tech_evals[2:]), 2) if len(all_tech_evals) > 2 else resume_tech_avg
        )

        # Overall Tech Average
        tech_slot_avg = round(sum(e.quality_score for e in all_tech_evals) / len(all_tech_evals), 2) if all_tech_evals else 0.0

        # Coding Average: from coding_score_details OR slot 9 evaluator score
        coding_avg = 0.0
        if has_coding:
            csd = state.coding_score_details
            if csd and any(k in csd for k in ["code_quality", "algorithmic_quality", "communication_score"]):
                code_q = float(csd.get("code_quality", 0))
                alg_q = float(csd.get("algorithmic_quality", 0))
                comm_q = float(csd.get("communication_score", 0))
                coding_avg = round((code_q + alg_q + comm_q) / 3.0, 2)
            elif 9 in scores and scores[9].quality_score is not None:
                coding_avg = round(scores[9].quality_score, 2)
            elif state.candidate_code and len(state.candidate_code.strip()) > 10:
                coding_avg = 8.5 if state.code_execution_passed else 4.5

        # HR Average: from HR evaluations (slots 10-12 or topic_id 'hr')
        hr_evals = [
            e for s_idx, e in scores.items()
            if (s_idx in range(10, 13) or (e.topic_id and "hr" in e.topic_id.lower())) and e.quality_score is not None
        ]
        hr_avg = round(sum(e.quality_score for e in hr_evals) / len(hr_evals), 2) if hr_evals else 0.0

        # ── 2. Department-Aware FPS Calculation ────────────────────────────────
        if not has_real_answers:
            fps = 0.0
            tech_slot_avg = 0.0
            resume_tech_avg = 0.0
            role_tech_avg = 0.0
            coding_avg = 0.0
            hr_avg = 0.0
            campus_verdict = "Needs Improvement"
            readiness_band = "Needs Work"
        else:
            fps = calculate_fps(dept, tech_slot_avg, coding_avg, hr_avg)
            campus_verdict = get_fresher_verdict(dept, fps)
            if campus_verdict == "Strong Hire":
                readiness_band = "Strong"
            elif campus_verdict in ["Hire", "Leaning Hire"]:
                readiness_band = "Developing"
            else:
                readiness_band = "Needs Work"

        # Weighted contributions based on department schema
        if has_coding:
            tech_weighted = round(tech_slot_avg * 0.45, 2)
            coding_weighted = round(coding_avg * 0.35, 2)
            hr_weighted = round(hr_avg * 0.20, 2)
        else:
            tech_weighted = round(tech_slot_avg * 0.60, 2)
            coding_weighted = 0.0
            hr_weighted = round(hr_avg * 0.40, 2)

        # Slots assessed / audit note
        unassessed = []
        if not all_tech_evals: unassessed.append("Technical (Slots 1-8)")
        if has_coding and coding_avg == 0.0 and not state.candidate_code: unassessed.append("Coding (Slot 9)")
        if not hr_evals: unassessed.append("HR Behavioral (Slots 10-12)")
        audit_note = (
            "All rounds fully assessed."
            if not unassessed
            else f"Rounds not assessed: {', '.join(unassessed)}"
        )

        # ── 3. Gemini Qualitative Synthesis vs Factual Fallback ───────────────────
        if not has_real_answers:
            report_json = {
                "readiness_band": "Needs Work",
                "verdict_reasoning": "The mock interview session was concluded without candidate verbal responses or code submissions.",
                "performance_summary": f"No responses were provided by {state.username} during this interview session across technical, live coding, and HR rounds. No marks were earned.",
                "technical_performance": "No verbal responses provided for technical concepts or resume projects.",
                "coding_performance": "No code was written or submitted in the live editor.",
                "hr_performance": "No behavioral responses provided.",
                "strengths": ["Joined the live interview environment"],
                "growth_areas": [
                    "Provide verbal responses to questions asked by the interviewer",
                    "Attempt writing code in the compiler during the coding phase",
                    "Complete all interview phases to receive a full assessment"
                ],
                "study_roadmap": [
                    "Practice verbalizing solutions to technical questions",
                    "Practice entry-level coding problems in Python/JavaScript",
                    "Prepare STAR method behavioral interview responses"
                ],
                "notable_moments": [],
                "private_interviewer_notes": "Session ended early without candidate responses."
            }
        else:
            qa_summary = "\n".join([
                f"[Slot {idx}] Q: {e.question[:120]}\nA: {e.answer[:160]}\nScore: {e.quality_score}/10"
                for idx, e in sorted(scores.items())
            ])

            # Extract specific weak topics from evaluations
            weak_topic_details = []
            for s_idx, e in sorted(scores.items()):
                if e.quality_score is not None and e.quality_score < 6.0 and e.answer and not e.answer.startswith("["):
                    weak_topic_details.append(
                        f"- Topic: {e.topic_title or f'Question {s_idx}'} (Score: {e.quality_score}/10)\n  Question: {e.question[:100]}\n  Candidate Gap: {e.feedback[:120]}"
                    )
            weak_topics_text = "\n".join(weak_topic_details[:4]) if weak_topic_details else "No major conceptual gaps identified; focus on advanced engineering depth."

            if has_coding:
                coding_challenge_summary = f"Coding Challenge: {state.coding_challenge_title or 'Live Coding Challenge'}\nCandidate Code: {state.candidate_code[:400] if state.candidate_code else 'No code written'}\nExecution Passed: {state.code_execution_passed}"
                coding_perf_guideline = "2 sentences on problem-solving approach and code clarity."
                coding_perf_summary_token = "Coding, "
                coding_breakdown_line = f"{coding_avg}/10"
            else:
                coding_challenge_summary = "Coding Round: Gated (Non-coding branch)"
                coding_perf_guideline = "Non-coding department — evaluated entirely on core domain competence and HR."
                coding_perf_summary_token = ""
                coding_breakdown_line = "N/A (Non-coding discipline)"

            system_instruction = (
                f"You are ReportAgent, an objective, evidence-based technical placement evaluator in {dept_profile.get('label', dept)}. "
                "CRITICAL: Base your evaluation strictly on the candidate's actual answers shown below. Do NOT invent projects or answers not in the log. "
                f"Tailor all growth areas and study roadmaps strictly to {dept} principles."
            )

            prompt = f"""
Candidate: {state.username} | Department: {dept_profile.get('label', dept)} | Role Applied: {state.role}

Performance Breakdown:
- Resume-Based Technical: {resume_tech_avg}/10
- Role-Based Technical: {role_tech_avg}/10
- Coding Challenge: {coding_breakdown_line}
- HR & Behavioral: {hr_avg}/10
- Composite FPS: {fps}/10 (Verdict: {campus_verdict})

Candidate Actual Q&A Log:
{qa_summary}

{coding_challenge_summary}

SPECIFIC WEAK AREAS FROM THIS SESSION:
{weak_topics_text}

Generate a clean placement report JSON:
{{
  "readiness_band": "{readiness_band}",
  "verdict_reasoning": "2 sentences explaining the hiring verdict referencing their actual answers and {dept} engineering depth.",
  "performance_summary": "3-sentence executive summary covering Resume, Technical, {coding_perf_summary_token}and HR performance.",
  "technical_performance": "2 sentences on technical depth across projects and {dept} fundamentals.",
  "coding_performance": "{coding_perf_guideline}",
  "hr_performance": "2 sentences on communication, teamwork, and learning curiosity.",
  "strengths": ["Evidence-backed strength 1 from answers", "Evidence-backed strength 2"],
  "growth_areas": ["Specific {dept} technical gap from answers", "Specific communication or practical application gap"],
  "study_roadmap": [
    "Week 1: <Specific {dept} topic from weak areas + actionable study action>",
    "Week 2: <Specific concept to revise or simulate>",
    "Week 3: <Practical project build or lab experiment to practice>",
    "Week 4: <Mock technical revision and interview preparation>"
  ],
  "notable_moments": ["Concrete moment from actual Q&A"],
  "private_interviewer_notes": "Objective notes on candidate readiness for campus recruiters."
}}
"""
            try:
                report_json = await gemini_queue.generate_json(
                    prompt,
                    system_instruction=system_instruction,
                    lane=GeminiLane.REPORT
                )
            except Exception as err:
                logger.warning(f"Gemini report synthesis error, using fallback: {err}")
                report_json = {}

        readiness_band = report_json.get("readiness_band") or (
            "Strong" if fps >= 7.5 else ("Developing" if fps >= 5.5 else "Needs Work")
        )

        # ── 5. Build Comprehensive Q&A Transcript & Evaluation Log ──────────────
        all_evals = state.evaluations if state.evaluations else list(scores.values())
        qa_records = []
        for idx, ev in enumerate(all_evals, 1):
            q_lower = (ev.question or "").lower()
            topic_lower = (ev.topic_title or "").lower()
            ans_str = ev.answer or ""

            if idx == 1 and ("intro" in q_lower or "yourself" in q_lower):
                category_name = "Self-Introduction"
                phase_name = "Introduction"
            elif idx in [1, 2, 7] or "project" in q_lower or "resume" in q_lower:
                category_name = "Resume-Based Technical"
                phase_name = "Technical"
            elif idx == 9 or "coding" in (ev.topic_id or "").lower() or "challenge:" in q_lower:
                category_name = "Coding Challenge"
                phase_name = "Coding"
            elif idx >= 10 or "hr" in (ev.topic_id or "").lower() or "behavioral" in topic_lower:
                category_name = "HR & Behavioral"
                phase_name = "HR & Behavioral"
            else:
                category_name = "Role-Based Technical"
                phase_name = "Technical"

            clean_q = ev.question
            if "\n---\n" in clean_q and phase_name == "Coding":
                clean_q = clean_q.replace("\n---\n", "\n\n")

            score_val = round((ev.quality_score or 0.0) * 10, 1)

            if phase_name == "Introduction":
                ideal_ans = "A concise self-introduction outlining educational background, primary technical projects, and career enthusiasm."
            elif phase_name == "Coding":
                ideal_ans = "Optimal response: state time complexity, account for edge cases, write clean code, and verify with a sample test case."
            elif phase_name == "HR & Behavioral":
                ideal_ans = "Top behavioral response follows STAR (Situation, Task, Action, Result) format with clear personal contribution."
            else:
                ideal_ans = "A complete response defines the concept clearly, explains how it works in practice, and provides a real code or project example."

            qa_records.append({
                "slot": idx,
                "phase": phase_name,
                "category": category_name,
                "type": phase_name.lower(),
                "topic": category_name,
                "question": clean_q,
                "answer": ans_str,
                "score": score_val,
                "relevance_score": round((ev.relevance_score or 0.0) * 10, 1),
                "depth_score": round((ev.depth_score or 0.0) * 10, 1),
                "quality_score": score_val,
                "feedback": ev.feedback or ("Candidate addressed the core points." if score_val >= 5.0 else "Candidate answer was brief or missed key details."),
                "ideal_answer": ideal_ans,
                "needs_followup": ev.needs_followup,
            })

        # Calculate final 0-100 scores
        resume_score_100 = round((resume_tech_avg or 0.0) * 10, 1)
        role_score_100 = round((role_tech_avg or 0.0) * 10, 1)
        coding_score_100 = round((coding_avg or 0.0) * 10, 1)
        hr_score_100 = round((hr_avg or 0.0) * 10, 1)
        overall_100 = round((fps or 0.0) * 10, 1)

        final_report = {
            # ── Meta ──────────────────────────────────────────────
            "interview_id": state.session_id,
            "session_id": state.session_id,
            "candidate_name": state.username,
            "role": state.role,
            "domain": dept,
            "department": dept,
            "department_label": dept_profile.get("label", dept),
            "interview_type": getattr(state, "interview_type", "full_mock"),
            "timestamp": datetime.now().isoformat(),

            # ── Freshers Placement Score (0-10 scale & 0-100 scale) ──
            "fps": fps,
            "freshers_placement_score": fps,
            "overall_score": overall_100,
            "score": overall_100,

            # ── Round Scores (0-100 scale) ─────────────────────────
            "resume_based_score": resume_score_100,
            "role_based_score": role_score_100,
            "technical_score": round((tech_slot_avg or 0) * 10, 1),
            "coding_score": coding_score_100,
            "hr_score": hr_score_100,
            "tech_weighted": tech_weighted,
            "coding_weighted": coding_weighted,
            "hr_weighted": hr_weighted,

            # ── Verdict ───────────────────────────────────────────
            "campus_verdict": campus_verdict,
            "readiness_band": readiness_band,
            "verdict_reasoning": report_json.get(
                "verdict_reasoning",
                f"Candidate achieved a '{campus_verdict}' rating with an FPS of {fps}/10 across Technical, Coding, and HR rounds."
            ),

            # ── Performance narratives ─────────────────────────────
            "performance_summary": report_json.get(
                "performance_summary",
                f"Candidate demonstrated {readiness_band.lower()} readiness for {state.role} positions."
            ),
            "technical_performance": report_json.get("technical_performance", "Technical round evaluation completed."),
            "coding_performance": report_json.get("coding_performance", f"Coding challenge: {state.coding_challenge_title}. Status: {'Passed' if state.code_execution_passed else 'Attempted'}."),
            "hr_performance": report_json.get("hr_performance", "HR behavioral round completed."),

            # ── Strengths & Growth ────────────────────────────────
            "strengths": report_json.get("strengths", ["Completed all interview rounds", "Demonstrated willingness to engage"]),
            "areas_for_improvement": report_json.get("growth_areas", ["Deepen algorithmic problem-solving", "Structure behavioral answers with STAR method"]),
            "growth_areas": report_json.get("growth_areas", []),

            # ── Study Roadmap ─────────────────────────────────────
            "career_roadmaps": report_json.get("study_roadmap", []),
            "study_roadmap": report_json.get("study_roadmap", []),

            # ── Notable Moments & Private Notes ───────────────────
            "notable_moments": report_json.get("notable_moments", []),
            "private_interviewer_notes": report_json.get("private_interviewer_notes", ""),

            # ── Detailed Feedback Arrays ──────────────────────────
            "technical_feedback": report_json.get("technical_feedback", ["Technical evaluation completed."]),
            "coding_feedback": report_json.get("coding_feedback", [f"Problem: {state.coding_challenge_title}. Status: {'Passed' if state.code_execution_passed else 'Attempted'}."]),
            "hr_behavioral_feedback": report_json.get("hr_behavioral_feedback", ["HR round completed."]),
            "communication_feedback": report_json.get("communication_feedback", ["Communication evaluated across all rounds."]),
            "tips_to_improve": report_json.get("tips_to_improve", ["Practice coding problems under time pressure", "Prepare STAR method stories"]),

            # ── Coverage & Audit ──────────────────────────────────
            "topic_coverage_summary": {
                "total_slots": 12,
                "tech_slots": len(state.tech_slot_scores),
                "coding_assessed": coding_avg is not None,
                "hr_slots": len(state.hr_slot_scores),
                "completed_slots": state.slot_index - 1,
                "skipped_slots": state.skipped_topics_count,
                "used_topics": state.used_topics,
                "audit_note": audit_note,
            },

            # ── Q&A Transcript & Evaluation Log ───────────────────
            "questions_answers": qa_records,

            # ── Concept Dependency Graph Intelligence Audit ──────
            "concept_graph_audit": {
                "nodes_traversed": state.graph_path_traversed,
                "nodes_mastered": state.graph_nodes_mastered,
                "nodes_struggled": state.graph_nodes_struggled,
                "highest_depth_reached": state.graph_depth_level,
                "active_archetype": state.graph_active_archetype,
                "total_concepts_evaluated": len(set(state.graph_path_traversed)),
                "mastery_rate": round(len(state.graph_nodes_mastered) / max(1, len(set(state.graph_path_traversed))) * 100, 1),
                "depth_mastery_level": "Architecture & Failure Modes" if state.graph_depth_level >= 3 else ("Applied Mechanics" if state.graph_depth_level == 2 else "Foundational Principles"),
            },

            # ── Raw Data ──────────────────────────────────────────
            "evaluations": [e.dict() for e in evals],
            "tech_slot_scores": state.tech_slot_scores,
            "coding_score_details": state.coding_score_details,
            "hr_slot_scores": state.hr_slot_scores,
            "notable_quotes": state.notable_quotes,
        }

        state.final_report = final_report
        state.phase = "COMPLETED"
        logger.info(f"Report generated for {state.username}: FPS={fps}/10, Verdict={campus_verdict}")
        return final_report
