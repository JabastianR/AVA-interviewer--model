from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field

class ProjectItem(BaseModel):
    name: Optional[str] = ""
    stack: List[str] = Field(default_factory=list)
    description: Optional[str] = ""

class InternshipItem(BaseModel):
    company: Optional[str] = ""
    role: Optional[str] = ""
    duration: Optional[str] = ""
    description: Optional[str] = ""

class CandidateProfile(BaseModel):
    skills: List[str] = Field(default_factory=list)
    projects: List[ProjectItem] = Field(default_factory=list)
    internships: List[InternshipItem] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)

TopicStatus = Literal["pending", "asked", "follow_up", "probing", "covered", "skipped"]
TopicType = Literal["internship", "project", "skill", "certification", "hr", "cs_fundamental", "debugging"]

class TopicUnit(BaseModel):
    id: str
    type: TopicType
    title: str
    details: str = ""
    status: TopicStatus = "pending"
    priority: int = 1  # 1: High (Resume/Intro Project), 2: Medium (CS Fundamentals), 3: Low (Peripheral)
    depth_level: str = "intermediate"  # foundational | intermediate | advanced
    score: Optional[float] = None
    notes: Optional[str] = None

class AnswerEvaluation(BaseModel):
    question: str
    answer: str
    topic_id: Optional[str] = None
    topic_title: Optional[str] = None
    relevance_score: float = 0.0  # 0 to 10
    depth_score: float = 0.0      # 0 to 10
    quality_score: float = 0.0    # 0 to 10
    feedback: str = ""
    needs_followup: bool = False

InterviewPhase = Literal["INIT", "INTRO", "COVERAGE_SETUP", "TECHNICAL", "CODING", "HR", "WRAP_UP", "EVALUATION", "COMPLETED"]
InterviewDomain = str

class InterviewSessionState(BaseModel):
    session_id: str
    username: str = "Candidate"
    role: str = "Software Engineer"
    domain: str = "CSE"
    department: str = "CSE"
    dept_profile: Dict[str, Any] = Field(default_factory=dict)
    coding_enabled: bool = True
    fresher_mode: bool = True
    interview_type: str = "full_mock"
    userId: Optional[str] = None
    mockTestId: Optional[str] = None
    maxViolationsAllowed: int = 3
    violationsDone: int = 0

    # ── Readiness & Lifecycle ───────────────────────────────────
    phase: InterviewPhase = "INIT"
    ready_signal_received: bool = False
    started_at: Optional[float] = None
    end_requested: bool = False
    end_reason: str = ""
    idle_seconds: float = 0.0
    consecutive_silence_count: int = 0
    last_transcript_status: str = "ok"
    disconnected_at: Optional[float] = None
    repeated_errors: int = 0

    intro_completed: bool = False
    self_intro_text: str = ""
    profile: Optional[CandidateProfile] = Field(default_factory=CandidateProfile)

    # ── Technical phase (8 adaptive slots per master prompt) ────
    coverage_queue: List[TopicUnit] = Field(default_factory=list)
    current_topic_index: int = 0
    question_count: int = 0
    max_technical_questions: int = 8

    # ── Per-slot structured scoring (Agent 1 internal) ──────────
    tech_slot_scores: List[Dict[str, Any]] = Field(default_factory=list)
    cumulative_tech_score: float = 0.0   # rolling avg of completed tech slots (0–10)
    time_tag: str = "OK"                  # "OK" | "YELLOW" | "RED"

    # ── Coding phase ────────────────────────────────────────────
    coding_challenge: str = ""
    coding_challenge_title: str = ""
    coding_challenge_data: Dict[str, Any] = Field(default_factory=dict)
    coding_language: str = "python"
    coding_starter_code: str = ""
    coding_sample_tests: List[Dict[str, Any]] = Field(default_factory=list)
    coding_hidden_tests: List[Dict[str, Any]] = Field(default_factory=list)
    candidate_code: str = ""
    code_execution_result: str = ""
    code_execution_passed: bool = False
    coding_followup_count: int = 0
    max_coding_followups: int = 3
    coding_completed: bool = False
    coding_approach_stated: bool = False  # True once candidate explains approach verbally
    proctor_telemetry: List[Dict[str, Any]] = Field(default_factory=list)

    # ── HR phase (3 questions: A, B, C per master prompt) ───────
    max_hr_questions: int = 3
    hr_topics: List[str] = Field(default_factory=lambda: [
        "proudest_work",        # Question A — always
        "adaptive_behavioral",  # Question B — adaptive on flag_for_hr
        "future_vision",        # Question C — always
    ])
    current_hr_index: int = 0
    hr_slot_scores: List[Dict[str, Any]] = Field(default_factory=list)
    notable_quotes: List[str] = Field(default_factory=list)

    # ── Slot Sequence & Topic Pools ──────────────────────────────
    # Slot mapping: 0 = INTRO, 1–8 = TECHNICAL, 9 = CODING, 10–12 = HR, 13+ = WRAP_UP
    slot_index: int = 0
    self_intro_topics: List[TopicUnit] = Field(default_factory=list)
    resume_topics: List[TopicUnit] = Field(default_factory=list)
    used_topics: List[str] = Field(default_factory=list)
    current_slot_topic: Optional[TopicUnit] = None
    current_slot_source: str = "self_intro"
    scores: Dict[int, AnswerEvaluation] = Field(default_factory=dict)
    pending_eval_tasks: List[str] = Field(default_factory=list)

    # ── Pacing & Rolling Budget ──────────────────────────────────
    phase_started_at: Optional[float] = None
    pacing_mode: str = "normal"
    last_answer_duration_seconds: float = 0.0
    skipped_topics_count: int = 0
    skip_flourish: bool = False

    # ── Multi-Agent Metadata Handoffs ────────────────────────────
    tech_summary: Dict[str, Any] = Field(default_factory=dict)
    coding_score_details: Dict[str, Any] = Field(default_factory=dict)
    hr_scores_details: List[Dict[str, Any]] = Field(default_factory=list)

    # ── Dynamic Question Engine & Phase Control ──────────────────
    last_control_signal: Dict[str, Any] = Field(default_factory=dict)
    current_depth: str = "intermediate"  # foundational | intermediate | advanced
    probed_topic_id: Optional[str] = None
    probing_count: int = 0

    # ── Graph Intelligence Telemetry ─────────────────────────────
    graph_current_node: Optional[str] = None
    graph_path_traversed: List[str] = Field(default_factory=list)
    graph_nodes_mastered: List[str] = Field(default_factory=list)
    graph_nodes_struggled: List[str] = Field(default_factory=list)
    graph_depth_level: int = 1   # 1 = Foundational, 2 = Applied/Mechanism, 3 = Architecture/Trade-Off
    style_history: List[str] = Field(default_factory=list)   # moves / reactions already used (human_voice.py)
    graph_active_archetype: str = "INITIAL"  # MECHANISM_PROBE | TRADEOFF_DILEMMA | FAILURE_MODE | CONTRAST_PROBE | EMPATHETIC_FALLBACK

    # ── Shared ───────────────────────────────────────────────────
    chat_history: List[Dict[str, Any]] = Field(default_factory=list)
    evaluations: List[AnswerEvaluation] = Field(default_factory=list)
    current_question: str = ""
    current_question_type: str = "general"
    final_report: Optional[Dict[str, Any]] = None
    created_at: str = ""
    updated_at: str = ""

    def is_phase_done(self, phase_name: str) -> bool:
        """Check if a specific phase has completed."""
        p_upper = phase_name.upper()
        if p_upper == "INTRO":
            return self.intro_completed or self.phase not in ["INIT", "INTRO"]
        elif p_upper == "TECHNICAL":
            return self.phase in ["CODING", "HR", "WRAP_UP", "EVALUATION", "COMPLETED"]
        elif p_upper == "CODING":
            return self.coding_completed or self.phase in ["HR", "WRAP_UP", "EVALUATION", "COMPLETED"]
        elif p_upper == "HR":
            return self.current_hr_index >= self.max_hr_questions or self.phase in ["WRAP_UP", "EVALUATION", "COMPLETED"]
        elif p_upper == "WRAP_UP":
            return self.phase in ["COMPLETED"]
        return False

    @staticmethod
    def get_phase_for_slot(slot: int, coding_enabled: bool = True) -> InterviewPhase:
        """
        Map slot index to phase.
        Slots 1–8:   TECHNICAL  (8-slot adaptive system)
        Slot  9:     CODING     (if coding_enabled, else transitions to HR)
        Slots 10–12: HR         (3 questions: A, B, C)
        Slot  13+:   WRAP_UP
        """
        if slot <= 0:
            return "INTRO"
        elif 1 <= slot <= 8:
            return "TECHNICAL"
        elif slot == 9:
            return "CODING" if coding_enabled else "HR"
        elif 10 <= slot <= 12:
            return "HR"
        return "WRAP_UP"
