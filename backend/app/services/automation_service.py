"""
Spidy AI — Automation Service
AI-powered document generation for proposals, resumes, invoices,
meeting notes, emails, blog posts, and LinkedIn content.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from app.services.ai_service import AIService

logger = logging.getLogger(__name__)


@dataclass
class AutomationResult:
    task_type: str
    content: str
    word_count: int


# ── Prompt Templates ──────────────────────────────────────────────────────────

_PROPOSAL_PROMPT = """
You are an expert Upwork proposal writer.

Write a professional, compelling Upwork proposal based on:
Job Title: {job_title}
Job Description: {job_description}
My Skills: {skills}
My Experience: {experience}
Budget: {budget}

Guidelines:
- Open with a hook that shows you understand the problem
- Highlight relevant experience concisely
- Add a clear call-to-action
- Keep it under 300 words
- Avoid generic phrases
- Sound human, confident, and professional
"""

_RESUME_PROMPT = """
You are an expert ATS (Applicant Tracking System) resume writer.

Create a clean, single-column, ATS-friendly resume for:
Name: {name}
Target Role: {target_role}
Experience: {experience}
Skills: {skills}
Education: {education}
Achievements: {achievements}

Strict formatting rules (for Word .docx and ATS parsing):
- Start with `# {name}` followed by a single line with `{target_role}`
- Use ONLY standard ATS section headings (`## Professional Summary`, `## Technical Skills`, `## Work Experience`, `## Education`, `## Key Achievements`)
- Do NOT use Markdown tables, emojis, icons, or HTML tags like `<br>`
- Use `- ` bullet points with strong action verbs and measurable impact
- Keep it clean, concise, and ready to open in Microsoft Word
"""

_INVOICE_PROMPT = """
Create a corporate, work-professional invoice in clean Markdown format:

Invoice #: {invoice_number}
Date: {date}
Client (Bill To): {client_name}
From (Provider): {freelancer_name}

Services Rendered:
{services}

Payment Terms: {payment_terms}
Bank / Payment Details: {payment_details}

Strict formatting rules:
- Start with `# INVOICE` and a clean metadata block (`**Invoice #:**`, `**Date:**`, `**From:**`, `**Bill To:**`)
- Put line items in a single clean Markdown table: `| # | Description | Qty / Hours | Unit Price | Line Total |`
- Follow with `## Summary` containing `**Subtotal:**`, `**Tax (0%):**`, and `**Total Amount Due:**`
- Add `## Payment Details` with terms and bank/UPI/PayPal details, plus a short professional closing note
- Do NOT use HTML tags like `<br>`
"""

_MEETING_NOTES_PROMPT = """
You are a professional meeting assistant.

Transform these raw meeting notes into a structured, professional document:

Meeting Title: {title}
Date: {date}
Attendees: {attendees}
Raw Notes: {notes}

Structure:
1. Meeting Summary (2-3 sentences)
2. Key Discussion Points
3. Decisions Made
4. Action Items (with owners if mentioned)
5. Next Steps

Be clear, professional, and actionable.
"""

_EMAIL_PROMPT = """
Write a professional email:
To: {recipient}
Subject: {subject}
Context: {context}
Tone: {tone}

Make it:
- Clear and concise
- Professional but {tone}
- Actionable
- Well-structured
"""

_BLOG_PROMPT = """
Write a high-quality blog post:
Title: {title}
Topic: {topic}
Target Audience: {audience}
Tone: {tone}
Key Points: {key_points}
Word Count Target: {word_count} words

Include:
- Engaging introduction
- Well-structured body with headers
- Practical examples
- Strong conclusion with a call-to-action

Output in clean Markdown.
"""

_LINKEDIN_PROMPT = """
Write an engaging LinkedIn post:
Topic: {topic}
Industry: {industry}
Key Message: {key_message}
Tone: {tone}

Guidelines:
- Hook in the first line
- 150-300 words
- Use line breaks for readability
- End with a question or call-to-action
- Include 3-5 relevant hashtags
"""


def _render_template(template: str, values: dict[str, object]) -> str:
    """Safely substitute {key} placeholders without failing on braces inside user values."""
    rendered = template
    for key, val in values.items():
        rendered = rendered.replace(f"{{{key}}}", str(val if val is not None else ""))
    return rendered


class AutomationService:
    """Generates professional documents using AI with structured prompt templates."""

    def __init__(self, ai_service: AIService) -> None:
        self._ai = ai_service

    async def generate(self, task_type: str, params: dict) -> AutomationResult:
        """Route to the correct generator based on task_type."""
        generators = {
            "proposal":       self._generate_proposal,
            "resume":         self._generate_resume,
            "invoice":        self._generate_invoice,
            "meeting_notes":  self._generate_meeting_notes,
            "email":          self._generate_email,
            "blog":           self._generate_blog,
            "linkedin":       self._generate_linkedin,
        }
        generator = generators.get(task_type)
        if not generator:
            raise ValueError(f"Unknown automation task type: {task_type}")

        content = await generator(params)
        return AutomationResult(
            task_type=task_type,
            content=content,
            word_count=len(content.split()),
        )

    async def _generate_proposal(self, p: dict) -> str:
        prompt = _render_template(_PROPOSAL_PROMPT, {
            "job_title": p.get("job_title", "Software Developer"),
            "job_description": p.get("job_description", ""),
            "skills": p.get("skills", ""),
            "experience": p.get("experience", ""),
            "budget": p.get("budget", "As discussed"),
        })
        return await self._ai.chat(
            [{"role": "user", "content": prompt}],
            system_prompt="You are an expert Upwork proposal writer. Follow instructions exactly.",
        )

    async def _generate_resume(self, p: dict) -> str:
        prompt = _render_template(_RESUME_PROMPT, {
            "name": p.get("name", ""),
            "target_role": p.get("target_role", ""),
            "experience": p.get("experience", ""),
            "skills": p.get("skills", ""),
            "education": p.get("education", ""),
            "achievements": p.get("achievements", ""),
        })
        return await self._ai.chat(
            [{"role": "user", "content": prompt}],
            system_prompt="You are a professional resume writer. Output clean Markdown.",
        )

    async def _generate_invoice(self, p: dict) -> str:
        prompt = _render_template(_INVOICE_PROMPT, {
            "invoice_number": p.get("invoice_number", "INV-001"),
            "date": p.get("date", ""),
            "client_name": p.get("client_name", ""),
            "freelancer_name": p.get("freelancer_name", ""),
            "services": p.get("services", ""),
            "payment_terms": p.get("payment_terms", "Net 30"),
            "payment_details": p.get("payment_details", ""),
        })
        return await self._ai.chat(
            [{"role": "user", "content": prompt}],
            system_prompt="You create professional invoices in Markdown format.",
        )

    async def _generate_meeting_notes(self, p: dict) -> str:
        prompt = _render_template(_MEETING_NOTES_PROMPT, {
            "title": p.get("title", "Team Meeting"),
            "date": p.get("date", ""),
            "attendees": p.get("attendees", ""),
            "notes": p.get("notes", ""),
        })
        return await self._ai.chat(
            [{"role": "user", "content": prompt}],
            system_prompt="You are a professional meeting notes writer.",
        )

    async def _generate_email(self, p: dict) -> str:
        prompt = _render_template(_EMAIL_PROMPT, {
            "recipient": p.get("recipient", ""),
            "subject": p.get("subject", ""),
            "context": p.get("context", ""),
            "tone": p.get("tone", "professional"),
        })
        return await self._ai.chat(
            [{"role": "user", "content": prompt}],
            system_prompt="You write professional emails.",
        )

    async def _generate_blog(self, p: dict) -> str:
        prompt = _render_template(_BLOG_PROMPT, {
            "title": p.get("title", ""),
            "topic": p.get("topic", ""),
            "audience": p.get("audience", "general readers"),
            "tone": p.get("tone", "informative"),
            "key_points": p.get("key_points", ""),
            "word_count": p.get("word_count", 800),
        })
        return await self._ai.chat(
            [{"role": "user", "content": prompt}],
            system_prompt="You are an expert blog writer. Output clean, engaging Markdown.",
        )

    async def _generate_linkedin(self, p: dict) -> str:
        prompt = _render_template(_LINKEDIN_PROMPT, {
            "topic": p.get("topic", ""),
            "industry": p.get("industry", "Technology"),
            "key_message": p.get("key_message", ""),
            "tone": p.get("tone", "professional"),
        })
        return await self._ai.chat(
            [{"role": "user", "content": prompt}],
            system_prompt="You create viral LinkedIn posts.",
        )
