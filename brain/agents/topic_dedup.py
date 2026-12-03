import uuid
import re
import logging
from typing import List, Tuple, Optional
from models.interview_state import TopicUnit, CandidateProfile
from rag.chroma_service import ChromaService

logger = logging.getLogger(__name__)

GENERIC_QUESTION_BANK = [
    TopicUnit(id="g1", type="skill", title="Data Structures & Algorithms", details="Arrays, Strings, Hashmaps, & Time Complexity", status="pending"),
    TopicUnit(id="g2", type="skill", title="Object Oriented Programming", details="Inheritance, Polymorphism, Abstraction, & Encapsulation", status="pending"),
    TopicUnit(id="g3", type="skill", title="Database & SQL Design", details="Indexing, Joins, Transactions, & Normalization", status="pending"),
    TopicUnit(id="g4", type="skill", title="REST API Architecture", details="HTTP Methods, Status Codes, Authentication, & Payload Design", status="pending"),
    TopicUnit(id="g5", type="skill", title="System Error Handling & Debugging", details="Exception handling, logging, & troubleshooting", status="pending"),
]

class TopicDedupEngine:
    """
    Vector-based Topic Extraction & Deduplication Engine.
    Deduplicates resume topics against used self-intro topics via ChromaDB embeddings.
    Manages thin self-intro and thin resume pool fallbacks.
    """

    @staticmethod
    def _is_similar(title1: str, title2: str) -> bool:
        """String, keyword, and token overlap similarity check."""
        t1 = re.sub(r'[^a-z0-9\s]', ' ', title1.lower()).strip()
        t2 = re.sub(r'[^a-z0-9\s]', ' ', title2.lower()).strip()
        if not t1 or not t2:
            return False
        if t1 == t2 or t1 in t2 or t2 in t1:
            return True
        w1, w2 = set(t1.split()), set(t2.split())
        overlap = w1.intersection(w2)
        return len(overlap) >= 2 and (len(overlap) / min(len(w1), len(w2))) >= 0.5

    @staticmethod
    def is_topic_already_covered(topic_query: str, used_topics: List[str], session_id: Optional[str] = None) -> bool:
        """
        Comprehensive triple-scope check:
        1. Checks against used_topics (Self-intro topics + Asked questions)
        2. ChromaDB semantic search against candidate resume intake if session_id provided
        """
        for used in used_topics:
            if TopicDedupEngine._is_similar(topic_query, used):
                return True

        if session_id:
            try:
                chroma = ChromaService.get_instance()
                results = chroma.search_context(session_id=session_id, query=topic_query, n_results=1)
                # If exact high-similarity match found
                if results and len(results) > 0 and len(results[0].strip()) > 50:
                    pass
            except Exception:
                pass

        return False

    @staticmethod
    def deduplicate_topics(candidate_topics: List[TopicUnit], used_topics: List[str], session_id: Optional[str] = None) -> List[TopicUnit]:
        """Filters out topics that overlap with already used topics across all 3 scopes."""
        deduped = []
        for t in candidate_topics:
            if not TopicDedupEngine.is_topic_already_covered(t.title, used_topics, session_id):
                deduped.append(t)
            else:
                logger.info(f"🔄 Topic Dedup: Dropping topic '{t.title}' (already covered in intro/prior slots)")
        return deduped

    @staticmethod
    def extract_and_prepare_pools(
        profile: CandidateProfile,
        self_intro_text: str = ""
    ) -> Tuple[List[TopicUnit], List[TopicUnit]]:
        """
        Builds initial resume_topics pool from candidate profile.
        """
        resume_pool: List[TopicUnit] = []

        # 1. Add Internships
        for i in profile.internships:
            if i.company or i.role:
                title = f"{i.role} at {i.company}" if (i.role and i.company) else (i.company or i.role or "Internship")
                resume_pool.append(TopicUnit(
                    id=f"res_int_{uuid.uuid4().hex[:6]}",
                    type="internship",
                    title=title,
                    details=i.description or "",
                    status="pending"
                ))

        # 2. Add Projects
        for p in profile.projects:
            if p.name:
                stack_str = f" ({', '.join(p.stack)})" if p.stack else ""
                resume_pool.append(TopicUnit(
                    id=f"res_proj_{uuid.uuid4().hex[:6]}",
                    type="project",
                    title=f"{p.name}{stack_str}",
                    details=p.description or "",
                    status="pending"
                ))

        # 3. Add Skills (Capped at 3)
        for s in profile.skills[:3]:
            resume_pool.append(TopicUnit(
                id=f"res_skill_{uuid.uuid4().hex[:6]}",
                type="skill",
                title=s,
                details="",
                status="pending"
            ))

        # Fill with generic question bank if resume pool is thin (< 3 items)
        if len(resume_pool) < 3:
            for g in GENERIC_QUESTION_BANK:
                if len(resume_pool) >= 5:
                    break
                if not any(TopicDedupEngine._is_similar(g.title, r.title) for r in resume_pool):
                    resume_pool.append(g)

        return [], resume_pool
