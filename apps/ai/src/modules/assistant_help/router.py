"""GET /assistant/help: how-to passages for the AI assistant (retrieval over bundled guides)."""

from fastapi import APIRouter, Query

from src.api.dependencies import AuthDep
from src.core.exceptions import ForbiddenError
from src.modules.assistant_help.retrieval import PORTAL_FILES, search_help

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.get("/help")
async def help_search(
    auth: AuthDep,
    q: str = Query(min_length=2, max_length=300),
    portal: str = Query(default="school-admin", max_length=24),
    k: int = Query(default=3, ge=1, le=5),
):
    if auth.school_id is None:
        raise ForbiddenError("School context required")
    if portal not in PORTAL_FILES:
        return {"query": q, "results": []}
    return {"query": q, "results": search_help(q, portal, k)}
