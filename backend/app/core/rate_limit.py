from sqlalchemy.orm import Session
from fastapi import HTTPException, Request, status

from app.core.cache import get_redis_client, increment_counter
from app.core.config import settings
from app.services.runtime_config_service import runtime_config_service


def _hit_limit(*, key: str, limit: int, window_seconds: int) -> bool:
    client = get_redis_client()
    if client is None:
        return False
    try:
        value = client.incr(key)
        if value == 1:
            client.expire(key, window_seconds)
        return int(value) > limit
    except Exception:  # noqa: BLE001
        return False


def _get_limit_config(db: Session) -> dict:
    retrieval = runtime_config_service.get_retrieval_config(db)
    return {
        "use_rate_limit": bool(retrieval.get("use_rate_limit", settings.enable_rate_limit)),
        "login_rate_limit": int(retrieval.get("login_rate_limit", settings.login_rate_limit)),
        "login_rate_limit_window_seconds": int(
            retrieval.get("login_rate_limit_window_seconds", settings.login_rate_limit_window_seconds)
        ),
        "chat_rate_limit": int(retrieval.get("chat_rate_limit", settings.chat_rate_limit)),
        "chat_rate_limit_window_seconds": int(
            retrieval.get("chat_rate_limit_window_seconds", settings.chat_rate_limit_window_seconds)
        ),
    }


def enforce_login_rate_limit(request: Request, db: Session) -> None:
    config = _get_limit_config(db)
    if not config["use_rate_limit"]:
        return
    client_host = request.client.host if request.client else "unknown"
    key = f"rag:ratelimit:login:{client_host}"
    if _hit_limit(
        key=key,
        limit=config["login_rate_limit"],
        window_seconds=config["login_rate_limit_window_seconds"],
    ):
        increment_counter("login_rate_limit_hits")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="登录请求过于频繁，请稍后再试",
        )


def enforce_chat_rate_limit(*, request: Request, user_id: int, db: Session) -> None:
    config = _get_limit_config(db)
    if not config["use_rate_limit"]:
        return
    client_host = request.client.host if request.client else "unknown"
    key = f"rag:ratelimit:chat:{user_id}:{client_host}"
    if _hit_limit(
        key=key,
        limit=config["chat_rate_limit"],
        window_seconds=config["chat_rate_limit_window_seconds"],
    ):
        increment_counter("chat_rate_limit_hits")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="问答请求过于频繁，请稍后再试",
        )
