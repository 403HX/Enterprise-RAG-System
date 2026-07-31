from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.cache import build_retrieval_cache_key, get_json, increment_counter, set_json
from app.models import Document, DocumentChunk
from app.rag.embeddings import embed_query
from app.rag.reranker import rerank
from app.rag.vector_store import search_chunks
from app.services.runtime_config_service import runtime_config_service


def retrieve(db: Session, kb_id: int, query: str, top_k: int) -> tuple[list[dict], bool]:
    retrieval_config = runtime_config_service.get_retrieval_config(db)
    candidate_count = max(int(retrieval_config["rerank_candidate_count"]), top_k)
    cache_key = build_retrieval_cache_key(
        kb_id=kb_id,
        query=query,
        top_k=top_k,
        use_reranker=retrieval_config["use_reranker"],
        rerank_candidate_count=candidate_count,
    )
    if retrieval_config["use_retrieval_cache"]:
        cached = get_json(cache_key)
        if isinstance(cached, list):
            increment_counter("retrieval_cache_hits")
            return cached[:top_k], True

    query_vector = embed_query(query)
    vector_hits = search_chunks(query_vector, candidate_count)

    merged: dict[tuple[int, int], dict] = {}
    for hit in vector_hits:
        payload = hit.get("payload", {}) if isinstance(hit, dict) else getattr(hit, "payload", {}) or {}
        score = float(hit.get("score", 0.0)) if isinstance(hit, dict) else float(getattr(hit, "score", 0.0))
        if payload.get("kb_id") != kb_id:
            continue
        key = (payload["document_id"], payload["chunk_index"])
        merged[key] = {
            "document_id": payload["document_id"],
            "file_name": payload["file_name"],
            "chunk_index": payload["chunk_index"],
            "content": payload["content"],
            "score": score,
            "source": "vector",
        }

    keyword_rows = db.scalars(
        select(DocumentChunk).where(
            DocumentChunk.kb_id == kb_id,
            DocumentChunk.chunk_text.contains(query[:50]),
        ).limit(candidate_count)
    ).all()
    doc_name_map = {item.id: item.file_name for item in db.scalars(select(Document).where(Document.kb_id == kb_id)).all()}
    for row in keyword_rows:
        key = (row.document_id, row.chunk_index)
        existing = merged.get(key)
        if existing:
            existing["score"] += 0.15
            existing["source"] = "hybrid"
        else:
            merged[key] = {
                "document_id": row.document_id,
                "file_name": doc_name_map.get(row.document_id, ""),
                "chunk_index": row.chunk_index,
                "content": row.chunk_text,
                "score": 0.3,
                "source": "keyword",
            }

    results = sorted(merged.values(), key=lambda item: item["score"], reverse=True)
    if retrieval_config["use_reranker"]:
        results = rerank(query, results[:candidate_count], top_k=top_k)
    results = results[:top_k]
    if retrieval_config["use_retrieval_cache"]:
        set_json(cache_key, results, int(retrieval_config["retrieval_cache_ttl_seconds"]))
        increment_counter("retrieval_cache_writes")
    return results, False
