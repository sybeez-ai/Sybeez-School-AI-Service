"""How-to retrieval for the school-admin AI assistant."""

from fastapi.testclient import TestClient

from src.main import app
from src.modules.assistant_help.retrieval import search_help, split_sections, tokens
from tests.security.jwks import bearer, mint

client = TestClient(app)
PATH = "/api/v1/ai/assistant/help"


def test_guide_is_split_into_titled_sections():
    sections = split_sections("# T\n\n## Mark attendance\nSteps.\n\n## Send a message\nMore.", "x.md")
    assert [s.title for s in sections] == ["Mark attendance", "Send a message"]
    assert sections[0].id == "mark-attendance"


def test_synonyms_normalise_school_words():
    assert "notice" in tokens("Draft a circular")
    assert "attendance" in tokens("who was absent")
    assert "timetable" in tokens("period clash")


def test_top_hit_is_the_task_asked_about():
    cases = {
        "how do I mark attendance for a class": "Mark attendance for a class",
        "draft a notice about the friday holiday": "Draft a holiday notice",
        "fix a timetable clash": "Build the timetable",
        "how to add a new student": "Add a student",
        "how should we handle a fee dispute": "Handle a fee dispute",
        "send a whatsapp message to parents": "Send a message",
        "onboard a new teacher": "Onboard a new teacher checklist",
        "correct a wrong attendance mark": "Handle an attendance dispute or correction",
    }
    for question, title in cases.items():
        hits = search_help(question)
        assert hits and hits[0]["title"] == title, (question, [h["title"] for h in hits])
        assert hits[0]["source"] == f"Help guide: {title}"


def test_unknown_portal_or_stopword_query_returns_nothing():
    assert search_help("the of and") == []
    assert search_help("attendance", portal="student") == []


def test_endpoint_requires_auth_and_returns_passages():
    assert client.get(PATH, params={"q": "attendance"}).status_code == 401
    res = client.get(PATH, params={"q": "mark attendance", "k": 2}, headers=bearer(mint(role="SCHOOL_ADMIN")))
    assert res.status_code == 200, res.text
    body = res.json()
    assert len(body["results"]) == 2
    assert body["results"][0]["title"] == "Mark attendance for a class"
    assert "Save" in body["results"][0]["text"]
