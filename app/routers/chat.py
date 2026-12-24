import asyncio

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from app.agent.tool_agent import chat_with_tools
from app.database import SessionLocal
from app.security import get_current_user
import logging

logger = logging.getLogger(__name__)

CHECK_CART = " No order has been placed, but your cart may have changed."


def describe_failure(exc: Exception) -> tuple[int, str]:
    """Map an agent failure to a safe status code and message."""

    status = getattr(exc, "status_code", None)
    name = type(exc).__name__

    if isinstance(exc, asyncio.TimeoutError) or name == "APITimeoutError":
        return 504, "The assistant took too long to respond." + CHECK_CART

    if status == 429:
        return 429, "The AI service is rate limited. Please wait and retry." + CHECK_CART

    if name == "APIConnectionError" or (status is not None and status >= 500):
        return 503, "The AI service is unavailable. Please retry shortly." + CHECK_CART

    return 500, "Chat request failed. Please try again."


router = APIRouter(prefix="/api/chat", tags=["Chat"])

security = HTTPBearer(auto_error=False)


class ChatRequest(BaseModel):
    message: str


def require_valid_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> str:
    """Reject missing, invalid or expired tokens before calling Gemini."""

    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="A valid Bearer token is required.",
        )

    with SessionLocal() as db:
        get_current_user(credentials, db)

    return credentials.credentials


@router.post("")
async def chat(
    request: ChatRequest,
    token: str = Depends(require_valid_token),
):
    if not request.message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    try:
        result = await chat_with_tools(
            user_message=request.message,
            bearer_token=token,
        )

        return {
            "reply": result.get("reply", ""),
            "tool_calls": result.get("tool_calls", []),
            "tool_results": result.get("tool_results", []),
        }

    except Exception as exc:
        logger.exception("Chat request failed")
        status_code, detail = describe_failure(exc)
        raise HTTPException(status_code=status_code, detail=detail) from exc