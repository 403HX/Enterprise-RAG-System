from pymilvus import Collection, CollectionSchema, DataType, FieldSchema, connections, utility

from app.core.config import settings


def connect_milvus() -> None:
    connections.connect(alias="default", host=settings.milvus_host, port=str(settings.milvus_port))


def get_milvus_collection() -> Collection:
    connect_milvus()
    return Collection(settings.milvus_collection)


def ensure_collection(vector_size: int) -> None:
    connect_milvus()
    if not utility.has_collection(settings.milvus_collection):
        fields = [
            FieldSchema(name="point_id", dtype=DataType.VARCHAR, max_length=64, is_primary=True),
            FieldSchema(name="document_id", dtype=DataType.INT64),
            FieldSchema(name="kb_id", dtype=DataType.INT64),
            FieldSchema(name="chunk_index", dtype=DataType.INT64),
            FieldSchema(name="file_name", dtype=DataType.VARCHAR, max_length=512),
            FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=8192),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=vector_size),
        ]
        schema = CollectionSchema(fields=fields, description="Enterprise RAG document chunks")
        collection = Collection(name=settings.milvus_collection, schema=schema)
        collection.create_index(
            field_name="embedding",
            index_params={
                "metric_type": "COSINE",
                "index_type": "HNSW",
                "params": {"M": 8, "efConstruction": 64},
            },
        )
    collection = Collection(settings.milvus_collection)
    collection.load()


def upsert_chunks(points: list[dict]) -> None:
    if not points:
        return
    vector_size = len(points[0]["vector"])
    ensure_collection(vector_size)
    collection = get_milvus_collection()
    collection.insert(
        [
            [item["id"] for item in points],
            [int(item["payload"]["document_id"]) for item in points],
            [int(item["payload"]["kb_id"]) for item in points],
            [int(item["payload"]["chunk_index"]) for item in points],
            [str(item["payload"]["file_name"])[:512] for item in points],
            [str(item["payload"]["content"])[:8192] for item in points],
            [item["vector"] for item in points],
        ]
    )
    collection.flush()
    collection.load()


def delete_document_chunks(document_id: int) -> None:
    connect_milvus()
    if not utility.has_collection(settings.milvus_collection):
        return
    collection = get_milvus_collection()
    collection.delete(expr=f"document_id == {int(document_id)}")
    collection.flush()


def search_chunks(query_vector: list[float], limit: int) -> list:
    connect_milvus()
    if not utility.has_collection(settings.milvus_collection):
        return []
    collection = get_milvus_collection()
    results = collection.search(
        data=[query_vector],
        anns_field="embedding",
        param={"metric_type": "COSINE", "params": {"ef": 64}},
        limit=limit,
        output_fields=["document_id", "kb_id", "chunk_index", "file_name", "content"],
    )
    hits = []
    for hit in results[0]:
        entity = hit.entity
        hits.append(
            {
                "score": float(hit.score),
                "payload": {
                    "document_id": entity.get("document_id"),
                    "kb_id": entity.get("kb_id"),
                    "chunk_index": entity.get("chunk_index"),
                    "file_name": entity.get("file_name"),
                    "content": entity.get("content"),
                },
            }
        )
    return hits
