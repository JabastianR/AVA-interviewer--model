import io
import math
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import inch
import docx
from db.mongodb import MongoDB
import motor.motor_asyncio

class ReportData(BaseModel):
    session_id: str
    candidate_name: str
    role: str
    department: Optional[str] = "CSE"
    department_label: Optional[str] = "Computer Science & Engineering"
    fps: Optional[float] = None
    campus_verdict: Optional[str] = None
    overall: float
    technical_score: float
    hr_score: float
    role_marks: float
    resume_marks: float
    technical_marks: float
    hr_marks: float
    total_marks: float
    industry_readiness: Optional[str] = None
    recruiter_perspective: Optional[str] = None
    strengths: List[str] = []
    improvements: List[str] = []
    technical_feedback: List[str] = []
    hr_feedback: List[str] = []
    communication_feedback: List[str] = []
    tips_to_improve: List[str] = []
    tech_stack_recommendations: List[str] = []
    career_roadmaps: List[str] = []
    questions_answers: List[dict] = []
    intro_performance: Optional[str] = None
    technical_performance: Optional[str] = None
    coding_performance: Optional[str] = None
    hr_performance: Optional[str] = None
    topic_coverage_summary: Optional[dict] = None

class ReportService:
    @staticmethod
    def _generate_radar_chart(data: ReportData) -> io.BytesIO:
        """
        Generates a 6-axis spider / radar chart using Matplotlib:
        1. Technical Depth
        2. Problem Solving
        3. Code Quality
        4. Communication
        5. STAR Completeness
        6. Cultural Fit
        Returns a high-res PNG BytesIO buffer.
        """
        is_non_coding = data.department in ['MECH', 'CIVIL', 'CHEM', 'BIO_TECH', 'BME', 'PROD', 'METALLURGY', 'MINING', 'AGRI', 'MBA']
        axis3_label = 'Core Engineering' if is_non_coding else 'Code Quality'

        categories = [
            'Technical Depth', 'Problem Solving', axis3_label,
            'Communication', 'STAR Completeness', 'Cultural Fit'
        ]
        num_vars = len(categories)

        # Scale raw values (0-100) to 0-10 radar scale with reasonable bounds
        tech_scaled = min(10.0, max(2.0, (data.technical_score or 65.0) / 10.0))
        overall_scaled = min(10.0, max(2.0, (data.overall or 65.0) / 10.0))
        hr_scaled = min(10.0, max(2.0, (data.hr_score or 65.0) / 10.0))

        values = [
            round(tech_scaled, 1),
            round(min(10.0, max(2.0, (tech_scaled * 0.6 + overall_scaled * 0.4))), 1),
            round(min(10.0, max(2.0, (overall_scaled * 0.7 + tech_scaled * 0.3))), 1),
            round(min(10.0, max(2.5, (hr_scaled * 0.7 + overall_scaled * 0.3))), 1),
            round(min(10.0, max(2.0, (hr_scaled * 0.8 + 1.5))), 1),
            round(min(10.0, max(3.0, (hr_scaled * 0.6 + overall_scaled * 0.4))), 1),
        ]
        values += values[:1]  # Close the radar polygon

        angles = [n / float(num_vars) * 2 * math.pi for n in range(num_vars)]
        angles += angles[:1]

        fig, ax = plt.subplots(figsize=(5.2, 4.2), subplot_kw=dict(polar=True), dpi=180)
        fig.patch.set_facecolor('#ffffff')
        ax.set_facecolor('#fdfefe')

        # Draw axis lines & labels
        plt.xticks(angles[:-1], categories, color='#1a1a2e', size=8.5, weight='bold')
        ax.tick_params(pad=14)

        # Y-axis ticks
        ax.set_rlabel_position(30)
        plt.yticks([2, 4, 6, 8, 10], ["2", "4", "6", "8", "10"], color="#888888", size=7)
        plt.ylim(0, 10)

        # Plot candidate polygon
        ax.plot(angles, values, color='#0284c7', linewidth=2, linestyle='solid')
        ax.fill(angles, values, color='#0284c7', alpha=0.22)

        # Draw benchmark target line (e.g. 7.5 placement standard)
        benchmark = [7.5] * (num_vars + 1)
        ax.plot(angles, benchmark, color='#16a34a', linewidth=1.2, linestyle='dashed', alpha=0.7)

        # Legend & title
        plt.legend(['Candidate', 'Industry Baseline (7.5)'], loc='upper right', bbox_to_anchor=(1.25, 1.12), fontsize=7.5)
        plt.tight_layout()

        img_buf = io.BytesIO()
        plt.savefig(img_buf, format='png', bbox_inches='tight', dpi=180)
        plt.close(fig)
        img_buf.seek(0)
        return img_buf

    @staticmethod
    def _sanitize_text(value, default: str = "") -> str:
        if value is None:
            return default
        if not isinstance(value, str):
            value = str(value)

        text = value.replace("\r\n", "\n").replace("\r", "\n")
        text = text.replace("&", "&amp;")
        text = text.replace("<", "&lt;").replace(">", "&gt;")
        text = text.replace("\n", "<br/>")
        text = " ".join(text.split())
        return text.strip() or default

    @staticmethod
    def generate_pdf(data: ReportData) -> bytes:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=A4,
            rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36
        )
        styles = getSampleStyleSheet()

        # --- Custom Styles ---
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        style_title = ParagraphStyle('CustomTitle', parent=styles['Title'], fontSize=18, spaceAfter=2, textColor=colors.HexColor('#1a1a2e'))
        style_subtitle = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#555555'), spaceAfter=10)
        style_h2 = ParagraphStyle('H2', parent=styles['Heading2'], fontSize=12, textColor=colors.HexColor('#16213e'), spaceBefore=12, spaceAfter=5)
        style_h3 = ParagraphStyle('H3', parent=styles['Heading3'], fontSize=10, textColor=colors.HexColor('#0f3460'), spaceBefore=8, spaceAfter=3)
        style_body = ParagraphStyle('Body', parent=styles['BodyText'], fontSize=9, leading=13, textColor=colors.HexColor('#333333'))
        style_label = ParagraphStyle('Label', parent=styles['BodyText'], fontSize=9, fontName='Helvetica-Bold', textColor=colors.HexColor('#1a1a2e'))
        style_ideal = ParagraphStyle('Ideal', parent=styles['BodyText'], fontSize=8.5, leading=12.5, textColor=colors.HexColor('#1a6b3c'), backColor=colors.HexColor('#eaf7ee'), borderPad=5)
        style_tip = ParagraphStyle('Tip', parent=styles['BodyText'], fontSize=8.5, leading=12, textColor=colors.HexColor('#5c3d00'), backColor=colors.HexColor('#fff8e1'), borderPad=5)
        style_mistake = ParagraphStyle('Mistake', parent=styles['BodyText'], fontSize=8.5, leading=12, textColor=colors.HexColor('#7b1f1f'))

        story = []

        # ── SECTION 1: HEADER & VERDICT BANNER ──────────────────────────────
        dept_name = data.department_label or data.department or "Engineering"
        dept_code = data.department or "ENG"
        story.append(Paragraph(f"🎓 Campus Placement Audit — {ReportService._sanitize_text(data.candidate_name)}", style_title))
        story.append(Paragraph(f"Discipline: <b>{ReportService._sanitize_text(dept_name)} ({dept_code})</b> &nbsp;|&nbsp; Target Role: <b>{ReportService._sanitize_text(data.role)}</b> &nbsp;|&nbsp; Date: {datetime.now().strftime('%d %b %Y')}", style_subtitle))

        fps_val = data.fps if data.fps is not None else round(data.overall / 10.0, 1)
        is_non_coding = dept_code in ['MECH', 'CIVIL', 'CHEM', 'BIO_TECH', 'BME', 'PROD', 'METALLURGY', 'MINING', 'AGRI', 'MBA']

        if data.campus_verdict:
            verdict_upper = data.campus_verdict.upper()
            if "STRONG" in verdict_upper or fps_val >= 7.5:
                verdict_color = colors.HexColor('#1a6b3c')
                verdict_bg = colors.HexColor('#eaf7ee')
                badge_title = f"🟢 VERDICT: {verdict_upper}"
            elif "HIRE" in verdict_upper or fps_val >= 5.5:
                verdict_color = colors.HexColor('#7d4e00')
                verdict_bg = colors.HexColor('#fff3cd')
                badge_title = f"🟡 VERDICT: {verdict_upper}"
            else:
                verdict_color = colors.HexColor('#7b1f1f')
                verdict_bg = colors.HexColor('#fdecea')
                badge_title = f"🔴 VERDICT: {verdict_upper}"
            verdict_text = f"Fresher Placement Score: {fps_val}/10.0 ({int(data.overall)}%). Evaluation calibrated specifically for {dept_name} fresher hiring benchmarks."
        elif data.overall >= 75:
            verdict_color = colors.HexColor('#1a6b3c')
            verdict_bg = colors.HexColor('#eaf7ee')
            badge_title = "🟢 PLACEMENT READY"
            verdict_text = f"FPS {fps_val}/10.0: Highly recommended candidate — ready for campus placement interviews."
        elif data.overall >= 55:
            verdict_color = colors.HexColor('#7d4e00')
            verdict_bg = colors.HexColor('#fff3cd')
            badge_title = "🟡 PRACTICE NEEDED"
            verdict_text = f"FPS {fps_val}/10.0: Good core foundation — targeted preparation required in discipline fundamentals."
        else:
            verdict_color = colors.HexColor('#7b1f1f')
            verdict_bg = colors.HexColor('#fdecea')
            badge_title = "🔴 TRAINING REQUIRED"
            verdict_text = f"FPS {fps_val}/10.0: Foundational gaps in discipline concepts. Focused revision required before campus placements."

        verdict_para = Paragraph(f"<b>{badge_title}</b> &nbsp;—&nbsp; {verdict_text}", ParagraphStyle('Verdict', parent=styles['Normal'], fontSize=9.5, textColor=verdict_color, alignment=TA_CENTER))
        verdict_table = Table([[verdict_para]], colWidths=[6.8*inch])
        verdict_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), verdict_bg),
            ('BOX', (0,0), (-1,-1), 1.2, verdict_color),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(verdict_table)
        story.append(Spacer(1, 10))

        # ── SECTION 2: PERFORMANCE SCORECARD & RADAR CHART ─────────────────
        formula_badge = "Discipline Formula: 60% Technical (Core Domain + Resume) • 40% HR Behavioral" if is_non_coding else "Discipline Formula: 40% Technical • 35% Coding • 25% HR Behavioral"
        story.append(Paragraph(f"📊 Performance Scorecard & Skill Radar &nbsp;<font size=8 color='#666666'>({formula_badge})</font>", style_h2))

        if is_non_coding:
            score_data = [
                ["Evaluation Component", "Marks Earned", "Max Marks", "Percentage"],
                [f"{dept_code} Core Domain Fundamentals", f"{int((data.technical_score or 0) * 0.35)}", "35", f"{int(data.technical_score or 0)}%"],
                ["Resume Projects & Applied Concepts", f"{int((data.technical_score or 0) * 0.25)}", "25", f"{int(data.technical_score or 0)}%"],
                ["HR Behavioral & Communication", f"{int((data.hr_score or 0) * 0.40)}", "40", f"{int(data.hr_score or 0)}%"],
                ["COMPOSITE PLACEMENT SCORE (FPS)", f"{fps_val}/10", "100", f"{int(data.overall)}%"],
            ]
        else:
            role_pct = int((data.role_marks / 35) * 100) if data.role_marks else 0
            resume_pct = int((data.resume_marks / 40) * 100) if data.resume_marks else 0
            score_data = [
                ["Evaluation Component", "Marks Earned", "Max Marks", "Percentage"],
                ["Role-Based Technical & CS Fundamentals", f"{int(data.role_marks)}", "35", f"{role_pct}%"],
                ["Resume Projects & Live Coding", f"{int(data.resume_marks)}", "40", f"{resume_pct}%"],
                ["HR Behavioral & Communication", f"{int(data.hr_marks)}", "25", f"{int(data.hr_score)}%"],
                ["COMPOSITE PLACEMENT SCORE (FPS)", f"{fps_val}/10", "100", f"{int(data.overall)}%"],
            ]

        score_table = Table(score_data, colWidths=[2.8*inch, 1.3*inch, 1.3*inch, 1.4*inch])
        score_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a1a2e')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cccccc')),
            ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#D3AF37')),
            ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
            ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, colors.HexColor('#f8f9fa')]),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ]))
        story.append(score_table)
        story.append(Spacer(1, 10))

        # ── Embed Spider / Radar Chart ──────────────────────────────────────
        try:
            radar_img_buf = ReportService._generate_radar_chart(data)
            radar_image = Image(radar_img_buf, width=4.2*inch, height=3.3*inch)
            radar_image.hAlign = 'CENTER'
            story.append(radar_image)
            story.append(Spacer(1, 10))
        except Exception as radar_err:
            pass

        # ── SECTION 2B: ROUND-BY-ROUND PERFORMANCE BREAKDOWN ───────────────
        story.append(Paragraph("📌 Round-by-Round Detailed Performance Breakdown", style_h2))

        round_items = [
            ("👤 Self-Introduction & Background", data.intro_performance or "Candidate presented their self-introduction and initial background."),
            ("⚡ Technical Depth & Concept Explanation", data.technical_performance or "Candidate explained technical concepts across project and resume domains."),
            ("🧩 Coding Challenge — Logic & Problem Solving", data.coding_performance or "Analyzed candidate's algorithmic thinking, problem-solving logic, and code structure."),
            ("🤝 HR & Behavioral Round Performance", data.hr_performance or "Evaluated candidate's behavioral responses, soft skills, and communication.")
        ]

        round_table_data = []
        for round_title, round_desc in round_items:
            p_title = Paragraph(f"<b>{round_title}</b>", style_label)
            p_desc = Paragraph(ReportService._sanitize_text(round_desc), style_body)
            round_table_data.append([p_title, p_desc])

        round_table = Table(round_table_data, colWidths=[2.2*inch, 4.6*inch])
        round_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f0f4f8')),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dddddd')),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ]))
        story.append(round_table)
        story.append(Spacer(1, 10))

        # ── SECTION 3: KEY STRENGTHS & CORE TECHNICAL GAPS ─────────────────
        story.append(Paragraph("💡 Key Strengths & Core Technical Gaps", style_h2))

        # Collect expanded strengths (up to 5 points)
        raw_strengths = data.strengths + [s for s in data.technical_feedback if "strong" in s.lower() or "good" in s.lower()]
        unique_strengths = []
        for s in raw_strengths:
            cleaned_s = ReportService._sanitize_text(s)
            if cleaned_s and cleaned_s not in unique_strengths:
                unique_strengths.append(cleaned_s)
        
        fallback_strengths = [
            "Demonstrated clear enthusiasm and willingness to tackle technical questions.",
            "Solid basic familiarity with core computing and web architecture concepts.",
            "Maintained a respectful and professional communication tone throughout.",
            "Attempted structured explanations for primary role-based prompts.",
            "Responded promptly without excessive pauses or hesitation."
        ]
        strengths_list = (unique_strengths + [s for s in fallback_strengths if s not in unique_strengths])[:5]

        # Collect expanded gaps (up to 6 points across Technical, HR, and Communication)
        raw_gaps = data.improvements + data.technical_feedback + data.hr_feedback + data.communication_feedback + data.tips_to_improve
        unique_gaps = []
        for g in raw_gaps:
            cleaned_g = ReportService._sanitize_text(g)
            if cleaned_g and cleaned_g not in unique_gaps and not any(pos in cleaned_g.lower() for pos in ["great", "excellent", "strong job"]):
                unique_gaps.append(cleaned_g)

        fallback_gaps = [
            "Technical Depth: Answers touch high-level terms without explaining internal execution mechanisms or data structures.",
            "STAR Method Alignment: Behavioral answers lack structured Situation, Task, Action, and measurable Result (STAR) framework.",
            "Project Ownership: Struggles to articulate specific personal contributions vs general team efforts in resume projects.",
            "Trade-off Justification: Unable to explain why a specific database, framework, or algorithm was selected over alternatives.",
            "Communication Structure: Responses tend to run on without clear opening definitions or concluding summary statements.",
            "Practical Examples: Lacks real-world code/system scenario examples when answering theoretical concepts."
        ]
        gaps_list = (unique_gaps + [g for g in fallback_gaps if g not in unique_gaps])[:6]

        insights_data = [
            [
                Paragraph("<b>✅ Demonstrated Key Strengths (Top 5)</b>", style_label),
                Paragraph("<b>⚠️ Critical Technical, Behavioral & Communication Gaps (Top 6)</b>", style_label)
            ],
            [
                Paragraph("<br/><br/>".join([f"<b>{i+1}.</b> {s}" for i, s in enumerate(strengths_list)]), style_body),
                Paragraph("<br/><br/>".join([f"<b>{i+1}.</b> {g}" for i, g in enumerate(gaps_list)]), style_body)
            ]
        ]
        insights_table = Table(insights_data, colWidths=[3.4*inch, 3.4*inch])
        insights_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (0,0), colors.HexColor('#eaf7ee')),
            ('BACKGROUND', (1,0), (1,0), colors.HexColor('#fdecea')),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cccccc')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#eeeeee')),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ]))
        story.append(insights_table)
        story.append(Spacer(1, 10))

        # ── SECTION 4: HIGH-PRIORITY QUESTION HIGHLIGHTS (TOP 3-4 FOCUS AREAS) ──
        if data.questions_answers:
            def _has_valid_focus_answer(answer: Optional[str]) -> bool:
                if not answer:
                    return False
                cleaned = answer.strip()
                if not cleaned:
                    return False
                lowered = cleaned.lower()
                invalid = {
                    "na", "n/a", "skip", "none", "idk",
                    "no response", "no answer", "not answered", "null"
                }
                if lowered in invalid:
                    return False
                if cleaned in {".", "..", "...", "-", "--"}:
                    return False
                return True

            scored_qs = [
                qa for qa in data.questions_answers
                if _has_valid_focus_answer(qa.get("answer"))
            ]
            lowest_scoring = sorted(scored_qs, key=lambda x: x.get("score", 0))[:4]

            if lowest_scoring:
                story.append(Paragraph("🎯 High-Priority Question Highlights (Top 3-4 Focus Areas)", style_h2))
                story.append(Paragraph("The questions below represent your biggest lost marks. Master these exact fixes and model answers for placement interviews:", style_body))
                story.append(Spacer(1, 6))

                for idx, qa in enumerate(lowest_scoring, 1):
                    q_text = ReportService._sanitize_text(qa.get("question", ""))
                    q_type = qa.get("type", "technical").upper()
                    score = qa.get("score", 0)
                    ans_text = (qa.get("answer") or "").strip()
                    ans_clean = ReportService._sanitize_text(ans_text) if ans_text else "<i>No answer recorded / Skipped.</i>"

                    gap_info = qa.get("gap_analysis", {})
                    missing = gap_info.get("missing_points", [])
                    if not missing:
                        missing = ["Answer lacked technical mechanisms and concrete real-world context."]

                    ideal = qa.get("ideal_answer", "")

                    story.append(Paragraph(f"<b>Focus Area {idx} [{q_type}]:</b> {q_text}", style_h3))
                    story.append(Paragraph(f"Score: <b><font color='#7b1f1f'>{score}/100</font></b>", style_body))
                    story.append(Paragraph("<b>Candidate's Given Response:</b>", style_label))
                    story.append(Paragraph(ans_clean, style_body))
                    story.append(Spacer(1, 3))

                    story.append(Paragraph("<b>The Gap (Why Marks Were Lost):</b>", style_label))
                    for m in missing[:2]:
                        story.append(Paragraph(f"&nbsp;&nbsp;• {ReportService._sanitize_text(m)}", style_body))

                    story.append(Paragraph("<b>Fresher Model Answer (3-Sentence Fix):</b>", style_label))
                    if ideal:
                        story.append(Paragraph(ReportService._sanitize_text(ideal[:500]), style_ideal))
                    else:
                        story.append(Paragraph("<i>Model answer unavailable for this question.</i>", style_ideal))
                    story.append(Spacer(1, 6))

        # ── SECTION 5: COMPLETE INTERVIEW TRANSCRIPT LOG ──────────────────
        if data.questions_answers:
            story.append(Paragraph("📜 Complete Interview Transcript Log", style_h2))
            story.append(Paragraph("Historical record of all questions asked and your exact recorded answers:", style_body))
            story.append(Spacer(1, 6))

            for i, qa in enumerate(data.questions_answers, 1):
                q_text = ReportService._sanitize_text(qa.get("question", ""))
                q_type = qa.get("type", "technical").upper()
                score = qa.get("score", 0)
                ans_text = (qa.get("answer") or "").strip()
                ans_clean = ReportService._sanitize_text(ans_text) if ans_text else "<i>No response recorded.</i>"
                transcription_source = qa.get("transcription_source")
                ideal_answer = qa.get("ideal_answer", "")

                story.append(Paragraph(f"<b>Q{i} [{q_type}] — Score: {score}/100</b>", style_label))
                story.append(Paragraph(f"<b>{q_text}</b>", style_body))
                story.append(Paragraph(f"<b>Your Transcript:</b> {ans_clean}", style_body))
                if transcription_source:
                    story.append(Paragraph(f"<b>Transcription source:</b> {ReportService._sanitize_text(str(transcription_source))}", style_body))
                
                # Add Suggested Answer
                story.append(Paragraph(f"<b>Suggested Answer:</b>", style_label))
                if ideal_answer:
                    story.append(Paragraph(ReportService._sanitize_text(ideal_answer[:500]), style_ideal))
                else:
                    story.append(Paragraph("<i>Suggested answer not available for this question.</i>", style_ideal))
                story.append(Spacer(1, 6))

        doc.build(story)
        return buf.getvalue()

    @staticmethod
    async def save_report_to_db(session_id: str, pdf_bytes: bytes):
        db = MongoDB.get_db()
        fs = motor.motor_asyncio.AsyncIOMotorGridFSBucket(db, bucket_name="reports")
        
        # Delete old report if exists (use ._id not ["_id"] for GridOut)
        cursor = fs.find({"filename": f"{session_id}.pdf"})
        async for file in cursor:
            await fs.delete(file._id)
            
        await fs.upload_from_stream(
            f"{session_id}.pdf",
            pdf_bytes,
            metadata={"contentType": "application/pdf"}
        )

    @staticmethod
    async def get_report_from_db(session_id: str) -> Optional[bytes]:
        db = MongoDB.get_db()
        fs = motor.motor_asyncio.AsyncIOMotorGridFSBucket(db, bucket_name="reports")
        
        try:
            buf = io.BytesIO()
            await fs.download_to_stream_by_name(f"{session_id}.pdf", buf)
            return buf.getvalue()
        except Exception as e:
            print(f"[DEBUG] GridFS fetch failed for {session_id}: {e}")
            return None

    @staticmethod
    def save_report_locally(session_id: str, pdf_bytes: bytes):
        """Save a copy of the PDF to the local Downloads folder if possible."""
        try:
            import os
            downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
            if os.path.exists(downloads_path):
                file_path = os.path.join(downloads_path, f"Interview_Report_{session_id}.pdf")
                with open(file_path, "wb") as f:
                    f.write(pdf_bytes)
                print(f"[INFO] PDF saved locally to: {file_path}")
            else:
                print(f"[WARNING] Downloads folder not found at {downloads_path}")
        except Exception as e:
            print(f"[WARNING] Local PDF save failed: {e}")
