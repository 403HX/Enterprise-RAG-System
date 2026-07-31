from functools import lru_cache

from app.core.config import settings
from app.rag.openai_client import get_openai_client


@lru_cache(maxsize=1)
def _get_local_embedding_model():
    if not settings.prefer_local_embedding:
        return None
    model_path = settings.local_embedding_model_path
    if not model_path.exists():
        return None

    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(str(model_path))


def _embed_texts_local(texts: list[str]) -> list[list[float]]:
    model = _get_local_embedding_model()
    if model is None:
        raise RuntimeError("local embedding model not available")
    vectors = model.encode(texts, normalize_embeddings=True)
    return vectors.tolist()


def _embed_texts_api(texts: list[str]) -> list[list[float]]:
    client = get_openai_client()
    response = client.embeddings.create(model=settings.embedding_model, input=texts)
    return [item.embedding for item in response.data]


def embed_texts(texts: list[str]) -> list[list[float]]:
    if settings.prefer_local_embedding and settings.local_embedding_model_path.exists():
        return _embed_texts_local(texts)
    return _embed_texts_api(texts)


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
