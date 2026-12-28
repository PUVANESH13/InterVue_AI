"""Isolated synthetic HR / Manager demo data.

IMPORTANT: Demo data is completely synthetic and NEVER touches Supabase
candidate tables or exposes any real candidate information.
"""

from datetime import datetime, timezone
from typing import Any


def build_demo_payload() -> dict[str, Any]:
    """Return a clearly labelled synthetic demo interview and sample feedback report."""
    now = datetime.now(timezone.utc).isoformat()
    return {
        "is_demo": True,
        "demo_label": "SYNTHETIC DEMO — Sample data only. No real candidate information is used.",
        "candidate": {
            "name": "Alex Rivera (Sample Candidate)",
            "target_role": "Junior Python Backend Developer",
            "experience_level": "Fresher / Final-year CS graduate",
            "resume_summary": (
                "Computer Science graduate who built a FastAPI task manager API with PostgreSQL "
                "and a campus library search tool using Python. Comfortable with REST APIs, Git, "
                "and SQL fundamentals."
            ),
        },
        "job_description": {
            "title": "Junior Python Backend Developer",
            "required_skills": ["Python", "FastAPI or Django", "SQL / PostgreSQL", "REST APIs", "Git"],
            "preferred_skills": ["Automated Testing (pytest)", "Basic Cloud Deployment", "API Security"],
        },
        "match_summary": {
            "matching_skills": ["Python", "FastAPI", "PostgreSQL", "REST APIs", "Git"],
            "missing_or_unclear_skills": ["Automated testing coverage", "Production monitoring & logging"],
            "preparation_notes": "Strong core overlap. Prepare concrete examples for testing, edge cases, and deployment.",
        },
        "sample_questions": [
            {
                "question_order": 1,
                "category": "self_introduction",
                "question_text": "Tell me briefly about yourself and why you are interested in this Junior Python Backend Developer role.",
            },
            {
                "question_order": 2,
                "category": "project_deep_dive",
                "question_text": "In your FastAPI task manager project, what was your personal contribution and how did you design the database schema?",
            },
            {
                "question_order": 3,
                "category": "jd_technical",
                "question_text": "How do you validate incoming JSON payloads and handle error responses cleanly in FastAPI?",
            },
            {
                "question_order": 4,
                "category": "problem_solving",
                "question_text": "If your campus library search API became slow with 50,000 books, what steps would you take to investigate and improve performance?",
            },
            {
                "question_order": 5,
                "category": "hr_behavioural",
                "question_text": "Describe a time you got stuck on a difficult bug. How did you work through it?",
            },
        ],
        "report": {
            "id": "demo-report-001",
            "interview_id": "demo-session-001",
            "candidate_name": "Alex Rivera (Sample Candidate)",
            "job_title": "Junior Python Backend Developer",
            "interview_date": now,
            "status": "completed",
            "overall_score": 81.5,
            "grade": "A",
            "score_available": True,
            "category_scores": {
                "technical_correctness": {"score": 84, "weight": 0.25, "notes": "Accurate explanation of FastAPI, Pydantic validation, and relational joins."},
                "relevance_completeness": {"score": 80, "weight": 0.15, "notes": "Most answers stayed focused and addressed the core question."},
                "project_understanding": {"score": 86, "weight": 0.20, "notes": "Clearly described personal ownership of the schema and authentication routes."},
                "problem_solving": {"score": 76, "weight": 0.15, "notes": "Mentioned indexing and pagination; could expand on query profiling."},
                "jd_knowledge": {"score": 78, "weight": 0.10, "notes": "Good REST basics; automated testing strategy was high level."},
                "communication_clarity": {"score": 85, "weight": 0.10, "notes": "Well-structured, concise explanations."},
                "hr_behavioural": {"score": 80, "weight": 0.05, "notes": "Constructive example of debugging methodically."},
            },
            "resume_jd_summary": {
                "target_role": "Junior Python Backend Developer",
                "summary": "Synthetic sample showing how resume evidence and JD skills align during practice.",
                "technical_and_project_knowledge": "Solid foundational backend knowledge demonstrated through project examples.",
                "answered_questions": 5,
                "total_questions": 5,
            },
            "strengths": [
                "Clearly explained Pydantic request validation and HTTP status codes in FastAPI.",
                "Took clear ownership of database table design and foreign key constraints.",
                "Structured answers logically with calm, concise phrasing.",
            ],
            "improvements": [
                "Include concrete pytest unit and integration testing examples when discussing API reliability.",
                "Explain how you inspect slow SQL queries (for example, EXPLAIN ANALYZE) before choosing an index.",
            ],
            "question_feedback": [
                {
                    "question_order": 1,
                    "question_text": "Tell me briefly about yourself and why you are interested in this Junior Python Backend Developer role.",
                    "candidate_transcript": "I am a final-year CS student focused on Python backend work. I built a FastAPI task manager and enjoy designing clean APIs and SQL schemas.",
                    "score": 83,
                    "feedback": "Clear and relevant introduction aligned with the role.",
                    "ai_sample_answer": "AI-generated example: Highlight one project metric or outcome, one core skill matching the JD, and what excites you about learning with the team.",
                },
                {
                    "question_order": 2,
                    "question_text": "In your FastAPI task manager project, what was your personal contribution and how did you design the database schema?",
                    "candidate_transcript": "I designed the users and tasks tables with foreign keys, wrote the CRUD endpoints, and tested them with Postman.",
                    "score": 86,
                    "feedback": "Good ownership and schema fundamentals. Mentioning automated tests would make it even stronger.",
                    "ai_sample_answer": "AI-generated example: Explain why you normalized users/tasks, how you indexed user_id for lookups, and one edge case you validated.",
                },
                {
                    "question_order": 3,
                    "question_text": "How do you validate incoming JSON payloads and handle error responses cleanly in FastAPI?",
                    "candidate_transcript": "I use Pydantic BaseModel schemas for validation and return HTTPException with clear status codes like 400 or 404.",
                    "score": 85,
                    "feedback": "Accurate and concise explanation of FastAPI validation patterns.",
                    "ai_sample_answer": "AI-generated example: Also note avoiding leaking internal stack traces in error responses and using consistent error schemas.",
                },
            ],
            "recommendations": [
                "Add pytest tests covering success, validation error, and unauthorized access cases to your FastAPI project.",
                "Practice explaining SQL indexing and pagination trade-offs with a small benchmark.",
                "Review structured logging practices (request IDs, no secrets or personal data in logs).",
            ],
            "limitations": [
                "This is a synthetic HR/Manager demo report and does not reflect any real person.",
            ],
            "disclaimer": (
                "SYNTHETIC DEMO REPORT — For product evaluation and interview practice only. "
                "Sample improved answers are AI-generated examples."
            ),
            "is_demo": True,
        },
    }
