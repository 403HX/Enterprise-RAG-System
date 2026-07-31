from app.core.config import settings


def chunk_text(text: str, chunk_size: int | None = None, overlap: int | None = None) -> list[str]:
    size = chunk_size or settings.chunk_size
    step_overlap = overlap if overlap is not None else settings.chunk_overlap

    normalized = " ".join(text.split())
    if not normalized:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = start + size
        chunks.append(normalized[start:end])
        start = max(end - step_overlap, start + 1)
    return chunks

