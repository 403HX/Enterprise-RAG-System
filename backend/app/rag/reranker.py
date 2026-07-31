from functools import lru_cache

from app.core.config import settings


@lru_cache(maxsize=1)
def _get_local_reranker():
    if not settings.enable_reranker:
        return None
    model_path = settings.local_rerank_model_path
    if not model_path.exists():
        return None

    from sentence_transformers import CrossEncoder

    return CrossEncoder(str(model_path))


def rerank(query: str, items: list[dict], top_k: int | None = None) -> list[dict]:
    if not items:
        return []

    model = _get_local_reranker()
    if model is None:
        return items[:top_k] if top_k is not None else items

    pairs = [(query, item["content"]) for item in items]
    scores = model.predict(pairs)

    ranked: list[dict] = []
    for item, score in zip(items, scores):
        ranked_item = dict(item)
        ranked_item["vector_score"] = item.get("score", 0.0)
        ranked_item["rerank_score"] = float(score)
        ranked_item["score"] = float(score)
        ranked.append(ranked_item)

    ranked.sort(key=lambda item: item["score"], reverse=True)
    return ranked[:top_k] if top_k is not None else ranked
