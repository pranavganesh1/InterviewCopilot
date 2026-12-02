from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.core.config import get_settings
from app.gateway.llm import chat_completion, get_http_client
from app.llm_access import SYSTEM

router = APIRouter(prefix="/dev", tags=["dev"])


class LLMCheckRequest(BaseModel):
    prompt: str


@router.post("/llm-check")
async def llm_check(body: LLMCheckRequest, request: Request):
    if get_settings().app_env != "local":
        raise HTTPException(status_code=404, detail="Not found")
    client = await get_http_client()
    content = await chat_completion(
        client,
        model="interview-chat",
        messages=[{"role": "user", "content": body.prompt}],
        mongo_db=request.app.state.mongo_db,
        request_id=request.headers.get("x-request-id"),
        user_id=SYSTEM,  # a dev probe of the admin route, not a user call
    )
    return {"content": content}
