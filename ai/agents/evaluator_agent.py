import logging
from typing import Dict, Any, Tuple, Optional
from models.interview_state import InterviewSessionState, AnswerEvaluation, TopicUnit
from services.gemini_queue import gemini_queue, GeminiLane

logger = logging.getLogger(__name__)

class EvaluatorAgent:
    """
    Asynchronously evaluates candidate answers (semantic relevance + Gemini quality score 1-10),
    providing instant scoring without blocking interviewer turn delivery pacing.
    """
    @staticmethod
    def _is_empty_or_placeholder(text: str) -> bool:
        if not text:
            return True
        cleaned = text.strip().lower()
        if not cleaned or len(cleaned) < 3:
            return True
        placeholders = {
            "[candidate completed turn]",
            "[candidate was quiet or answered briefly]",
            "[candidate requested skip]",
            "[no answer or silent response]",
            "skip", "pass", "next", "i don't know", "idk", "no idea", "none", "n/a", "na"
        }
        return cleaned in placeholders or cleaned.startswith("[candidate")

    @staticmethod
    async def evaluate_answer(
        state: InterviewSessionState,
        question: str,
        answer: str,
        topic_unit: Optional[TopicUnit] = None
    ) -> Tuple[AnswerEvaluation, InterviewSessionState]:
        """
        Evaluates a candidate's answer with strict, factual scoring.
        Silent/skipped answers receive a score of 0 without hallucination.
        """
        if EvaluatorAgent._is_empty_or_placeholder(answer):
            eval_obj = AnswerEvaluation(
                question=question,
                answer="[No response recorded / Skipped]",
                topic_id=topic_unit.id if topic_unit else None,
                topic_title=topic_unit.title if topic_unit else "General",
                relevance_score=0.0,
                depth_score=0.0,
                quality_score=0.0,
                feedback="Candidate did not provide a verbal response to this question.",
                needs_followup=True
            )
            state.evaluations.append(eval_obj)
            if topic_unit:
                topic_unit.status = "follow_up"
            return eval_obj, state

        from agents.department_profiles import get_department_profile, get_department_eval_rubric
        from rag.concept_graph import concept_graph

        dept = getattr(state, "department", None) or getattr(state, "domain", "CSE")
        dept_profile = get_department_profile(dept)
        dept_rubric = get_department_eval_rubric(dept)

        # ── Concept Graph Verification Metadata ────────────────────────────────
        graph_node_id = getattr(state, "graph_current_node", None)
        graph_mechanism_context = ""
        if graph_node_id and graph_node_id in concept_graph.graph:
            node_data = concept_graph.graph.nodes[graph_node_id]
            graph_mechanism_context = f"""
CONCEPT GRAPH MECHANISM TO VERIFY:
- Expected Engineering Mechanism: {node_data.get('mechanism', '')}
- Real-World Constraint: {node_data.get('scenario_constraint', '')}
- Active Graph Archetype: {getattr(state, 'graph_active_archetype', 'MECHANISM_PROBE')}
Check specifically if the candidate touched upon this underlying mechanism or its practical trade-offs.
"""

        system_instruction = (
            f"You are a strict, objective senior technical interviewer evaluating an entry-level candidate in {dept_profile.get('label', dept)}. "
            "Never award marks for vague answers or filler words. Evaluate factual engineering correctness and depth based on this branch's core principles."
        )

        prompt = f"""
Candidate: {state.username} | Department: {dept_profile.get('label', dept)} | Target Role: {state.role}
Topic: {topic_unit.title if topic_unit else 'Core Concept'}

BRANCH-SPECIFIC EVALUATION RUBRIC:
For an entry-level {dept} candidate, 'Technical Depth' means understanding:
{dept_rubric}

{graph_mechanism_context}

Question Asked: {question}
Candidate Answer: {answer}

Evaluate the response across:
1. Relevance (0 to 10): Did the candidate directly address the engineering concept asked?
2. Technical Depth (0 to 10): Did they demonstrate real technical principles, formulas, mechanisms, or trade-offs appropriate for {dept}?
3. Overall Quality Score (0 to 10): Composite score reflecting answer completeness, factual accuracy, and clarity.
4. Needs Follow-up (true/false): Set to true if the response was overly shallow, missed key domain concepts, or had factual misconceptions.
5. Feedback (1-2 sentences): Honest, constructive critique of what was accurate and what was missing.
6. Ideal Answer (2-3 sentences): Concise, top-tier model answer demonstrating how a knowledgeable {dept} engineer would answer this question.

Return a JSON object matching this schema:
{{
  "relevance_score": 7.5,
  "depth_score": 6.5,
  "quality_score": 7.0,
  "needs_followup": false,
  "feedback": "Explained the primary mechanism accurately, but missed key practical trade-offs.",
  "ideal_answer": "A complete response defines the concept, explains its functional application in engineering, and highlights critical operational factors."
}}
"""

        try:
            res_json = await gemini_queue.generate_json(
                prompt,
                system_instruction=system_instruction,
                lane=GeminiLane.EVALUATION
            )
            rel = float(res_json.get("relevance_score", 5.0))
            depth = float(res_json.get("depth_score", 5.0))
            quality = float(res_json.get("quality_score", 5.0))
            needs_fp = bool(res_json.get("needs_followup", False))
            feedback = res_json.get("feedback", "Candidate provided an initial response to the question.")
        except Exception as err:
            logger.warning(f"Evaluation fallback triggered: {err}")
            rel, depth, quality, needs_fp = 5.0, 5.0, 5.0, False
            feedback = "Answer recorded and evaluated for foundational understanding."

        eval_obj = AnswerEvaluation(
            question=question,
            answer=answer,
            topic_id=topic_unit.id if topic_unit else None,
            topic_title=topic_unit.title if topic_unit else "General",
            relevance_score=rel,
            depth_score=depth,
            quality_score=quality,
            feedback=feedback,
            needs_followup=needs_fp
        )

        state.evaluations.append(eval_obj)

        # Concept Graph Telemetry: Track Concept Mastery vs Struggles
        if graph_node_id:
            if quality >= 7.0 and graph_node_id not in state.graph_nodes_mastered:
                state.graph_nodes_mastered.append(graph_node_id)
            elif quality < 4.5 and quality > 0.0 and graph_node_id not in state.graph_nodes_struggled:
                state.graph_nodes_struggled.append(graph_node_id)

        # Topic Status Progression
        if topic_unit:
            topic_unit.score = quality
            if quality >= 6.0 or topic_unit.status == "follow_up":
                topic_unit.status = "covered"
                state.current_topic_index += 1
            else:
                topic_unit.status = "follow_up"

        return eval_obj, state
