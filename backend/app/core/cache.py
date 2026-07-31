import hashlib
import json
from functools import lru_cache

import redis

from app.core.config import settings


@lru_cache(maxsize=1)
def get_redis_client():
    try:
        return redis.from_url(settings.redis_url, decode_responses=True)
    except Exception:  # noqa: BLE001
        return None


def build_retrieval_cache_key(*, kb_id: int, query: str, top_k: int, use_reranker: bool, rerank_candidate_count: int) -> str:
    normalized_query = query.strip()
    raw = f"{kb_id}|{normalized_query}|{top_k}|{int(use_reranker)}|{rerank_candidate_count}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"rag:retrieval:kb:{kb_id}:{digest}"


def build_answer_cache_key(*, kb_id: int, model_name: str, prompt: list[dict]) -> str:
    raw = json.dumps(
        {
            "kb_id": kb_id,
            "model_name": model_name,
            "prompt": prompt,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"rag:answer:kb:{kb_id}:{digest}"


def get_json(key: str):
    client = get_redis_client()
    if client is None:
        return None
    try:
        value = client.get(key)
        return json.loads(value) if value else None
    except Exception:  # noqa: BLE001
        return None


def increment_counter(name: str, amount: int = 1) -> None:
    client = get_redis_client()
    if client is None:
        return
    try:
        client.incrby(f"rag:stats:{name}", amount)
    except Exception:  # noqa: BLE001
        return


def get_counter(name: str) -> int:
    client = get_redis_client()
    if client is None:
        return 0
    try:
        value = client.get(f"rag:stats:{name}")
        return int(value) if value is not None else 0
    except Exception:  # noqa: BLE001
        return 0


def set_json(key: str, value, ttl_seconds: int) -> None:
    client = get_redis_client()
    if client is None:
        return
    try:
        client.setex(key, ttl_seconds, json.dumps(value, ensure_ascii=False))
    except Exception:  # noqa: BLE001
        return


def invalidate_retrieval_cache(kb_id: int) -> None:
    client = get_redis_client()
    if client is None:
        return
    pattern = f"rag:retrieval:kb:{kb_id}:*"
    try:
        keys = list(client.scan_iter(match=pattern))
        if keys:
            client.delete(*keys)
    except Exception:  # noqa: BLE001
        return


def invalidate_answer_cache(kb_id: int) -> None:
    client = get_redis_client()
    if client is None:
        return
    pattern = f"rag:answer:kb:{kb_id}:*"
    try:
        keys = list(client.scan_iter(match=pattern))
        if keys:
            client.delete(*keys)
    except Exception:  # noqa: BLE001
        return
