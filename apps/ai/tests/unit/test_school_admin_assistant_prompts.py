"""The school-admin assistant says "AI assistant", grounds counts in tools, and confirms writes."""

from src.modules.voice.agent import SCHOOL_ADMIN_SYSTEM, STEP_SYSTEM
from src.providers.gemini_live import build_system_prompt


def test_school_admin_voice_prompt_is_the_ai_assistant_with_tools():
    prompt = build_system_prompt(portal="school-admin", page="/school-admin/attendance")
    assert prompt.startswith("You are the AI assistant")
    assert "AI teacher" not in prompt
    for tool in ("school_summary", "open_page", "draft_notice", "confirm_action", "cancel_action"):
        assert tool in prompt
    assert "Shall I go ahead?" in prompt


def test_other_staff_portals_do_not_get_school_admin_tools():
    teacher = build_system_prompt(portal="teacher")
    assert "AI assistant" in teacher
    assert "school_summary" not in teacher


def test_student_voice_stays_the_ai_teacher():
    student = build_system_prompt(portal="student")
    assert "school_summary" not in student


def test_chat_prompt_uses_exact_counts_sources_and_confirmation():
    assert "never call yourself \"AI teacher\"" in SCHOOL_ADMIN_SYSTEM
    assert "school_summary" in SCHOOL_ADMIN_SYSTEM
    assert "Never count rows" in SCHOOL_ADMIN_SYSTEM
    assert "Source:" in SCHOOL_ADMIN_SYSTEM
    assert "confirmation card" in SCHOOL_ADMIN_SYSTEM
    assert "search_help" in SCHOOL_ADMIN_SYSTEM


def test_step_prompt_keeps_the_names_apart():
    assert "AI assistant for everyone else" in STEP_SYSTEM


def test_school_admin_system_has_today_and_no_placeholders():
    from datetime import datetime

    from src.modules.voice.agent import school_admin_system

    prompt = school_admin_system(datetime(2026, 11, 29, 9, 0))
    assert "Today is Sunday, 29 November 2026 (2026-11-29)." in prompt
    assert "MUST call draft_notice" in prompt
    assert "never leave placeholders" in prompt
