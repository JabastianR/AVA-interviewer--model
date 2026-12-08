import os
import io
import uuid
import asyncio
import logging
from typing import Tuple, List, Dict, Any
from pypdf import PdfReader
import pdfplumber

from models.interview_state import CandidateProfile, TopicUnit, ProjectItem, InternshipItem
from services.gemini_queue import gemini_queue
from rag.chroma_service import ChromaService
from rag.concept_graph import concept_graph

logger = logging.getLogger(__name__)

# ── Scale: CPU-heavy work (PDF parsing, embeddings) must never block the event loop that serves every live interview.
# It runs in worker threads, and at most RESUME_WORKERS jobs run at once per replica, the rest wait their turn.
MAX_RESUME_PAGES = int(os.getenv("MAX_RESUME_PAGES", "6"))
_HEAVY_SEM = None


def _heavy_sem() -> asyncio.Semaphore:
    global _HEAVY_SEM
    if _HEAVY_SEM is None:
        _HEAVY_SEM = asyncio.Semaphore(int(os.getenv("RESUME_WORKERS", "3")))
    return _HEAVY_SEM


async def run_heavy(fn, *args):
    async with _heavy_sem():
        return await asyncio.to_thread(fn, *args)

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract text from PDF using pdfplumber with fallback to pypdf."""
    text = ""
    # Try pdfplumber
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages[:MAX_RESUME_PAGES]:        # a resume is 1-3 pages; cap to protect the server
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        logger.warning(f"pdfplumber extraction failed: {e}. Falling back to PyPDF.")

    if not text.strip():
        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
            for page in reader.pages[:MAX_RESUME_PAGES]:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        except Exception as e:
            logger.error(f"PyPDF extraction also failed: {e}")

    return text.strip()

class ResumeIntakeAgent:
    """
    Parses resume PDF, performs structured LLM extraction into CandidateProfile,
    builds priority topic coverage queue, and indexes chunks into ChromaDB.
    """
    @staticmethod
    async def process_resume(session_id: str, pdf_bytes: bytes, role: str = "Software Engineer") -> Tuple[CandidateProfile, List[TopicUnit]]:
        raw_text = await run_heavy(extract_text_from_pdf, pdf_bytes)
        
        # Fallback text if parsing failed completely or scanned image
        if not raw_text.strip():
            logger.warning("Resume text empty or unparseable. Utilizing generic profile fallback.")
            raw_text = f"Fresher candidate applying for {role}. Skills include Python, Data Structures, Algorithms, SQL, Web Development."

        # 1. Structured LLM Extraction via Gemini
        system_instruction = (
            "You are an expert resume parser for engineering freshers. Extract structured information from the candidate's resume text."
        )
        prompt = f"""
Target Role: {role}

Resume Text:
{raw_text}

Extract a JSON object matching this exact schema:
{{
  "skills": ["skill1", "skill2", ...],
  "projects": [
    {{"name": "Project Name", "stack": ["Python", "FastAPI"], "description": "Brief description"}}
  ],
  "internships": [
    {{"company": "Company Name", "role": "Role Title", "duration": "3 months", "description": "Brief description"}}
  ],
  "certifications": ["Cert 1", "Cert 2"],
  "achievements": ["Achievement 1"]
}}
"""
        extracted = await gemini_queue.generate_json(prompt, system_instruction=system_instruction)
        
        skills = extracted.get("skills", [])
        raw_projects = extracted.get("projects", [])
        raw_internships = extracted.get("internships", [])
        certs = extracted.get("certifications", [])
        achievements = extracted.get("achievements", [])

        def _clean_dict(d: dict) -> dict:
            return {k: ("" if v is None else v) for k, v in d.items()}

        projects = [ProjectItem(**_clean_dict(p)) if isinstance(p, dict) else ProjectItem(name=str(p)) for p in (raw_projects or [])]
        internships = [InternshipItem(**_clean_dict(i)) if isinstance(i, dict) else InternshipItem(company=str(i)) for i in (raw_internships or [])]

        profile = CandidateProfile(
            skills=skills,
            projects=projects,
            internships=internships,
            certifications=certs,
            achievements=achievements
        )

        # 2. Build Topic Coverage Queue
        # Priority order: Internships -> Projects -> Top Skills (capped 3-4) -> Certifications
        coverage_queue: List[TopicUnit] = []

        # A. Internships
        for idx, item in enumerate(profile.internships):
            title = f"Internship: {item.company} ({item.role})" if item.company else f"Internship #{idx+1}"
            details = f"Role: {item.role}. Duration: {item.duration}. Description: {item.description}"
            coverage_queue.append(TopicUnit(
                id=f"topic_internship_{idx}",
                type="internship",
                title=title,
                details=details,
                status="pending"
            ))

        # B. Projects
        for idx, item in enumerate(profile.projects):
            title = f"Project: {item.name}" if item.name else f"Project #{idx+1}"
            stack_str = ", ".join(item.stack) if item.stack else "General Stack"
            details = f"Tech Stack: {stack_str}. Description: {item.description}"
            coverage_queue.append(TopicUnit(
                id=f"topic_project_{idx}",
                type="project",
                title=title,
                details=details,
                status="pending"
            ))

        # C. Top Skills (Capped at 3-4, prioritized by Concept Graph connectivity)
        top_skills = profile.skills[:4]
        for idx, skill in enumerate(top_skills):
            matched_node = concept_graph.match_concept_node(skill)
            if matched_node and matched_node in concept_graph.graph:
                node_data = concept_graph.graph.nodes[matched_node]
                title = f"Core Skill: {node_data['display_name']}"
                details = f"Concept Graph [{matched_node}]: {node_data['mechanism']}. Constraint: {node_data['scenario_constraint']}"
            else:
                title = f"Core Skill: {skill}"
                details = f"Technical skill listed on candidate resume: {skill}"

            coverage_queue.append(TopicUnit(
                id=f"topic_skill_{idx}",
                type="skill",
                title=title,
                details=details,
                status="pending"
            ))

        # D. Certifications (if space allows)
        for idx, cert in enumerate(profile.certifications[:2]):
            coverage_queue.append(TopicUnit(
                id=f"topic_cert_{idx}",
                type="certification",
                title=f"Certification: {cert}",
                details=f"Candidate certification: {cert}",
                status="pending"
            ))

        # E. Generic Fallback Pool if queue is empty
        if not coverage_queue:
            logger.info("No internships or projects found on resume; appending generic role-based topic queue.")
            fallback_topics = [
                ("Data Structures & Algorithms", "Core CS concepts, arrays, trees, graphs, sorting, and algorithmic complexity."),
                ("Object Oriented Programming", "OOP principles: Encapsulation, Inheritance, Polymorphism, Abstraction."),
                ("Database Management & SQL", "Relational database concepts, normalization, indexing, SQL query writing."),
                ("Web & API Architecture", "RESTful APIs, HTTP methods, authentication, client-server concepts.")
            ]
            for idx, (ft_title, ft_details) in enumerate(fallback_topics):
                coverage_queue.append(TopicUnit(
                    id=f"topic_fallback_{idx}",
                    type="skill",
                    title=ft_title,
                    details=ft_details,
                    status="pending"
                ))

        # 3. Index resume chunks into ChromaDB
        chroma = ChromaService.get_instance()
        
        words = raw_text.split()
        chunks = []
        chunk_size = 200
        for i in range(0, len(words), chunk_size):
            chunks.append(" ".join(words[i:i+chunk_size]))
        
        def _index():
            chroma.create_session_collection(session_id)
            if chunks:
                chroma.index_resume_chunks(session_id, chunks)
        try:
            await run_heavy(_index)
        except Exception as e:        # the interview works without resume search; never fail the start because of it
            logger.warning(f"Resume indexing skipped: {e}")

        return profile, coverage_queue
