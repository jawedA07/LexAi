import logging
from typing import List, Dict, Any
import chromadb
from app.config import settings

logger = logging.getLogger(__name__)

_model = None


def get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        logger.info("Loading embedding model...")
        _model = SentenceTransformer("all-MiniLM-L6-v2")
        logger.info("Embedding model loaded")
    return _model


def get_chroma_client():
    return chromadb.PersistentClient(path=settings.CHROMA_DIR)


class EmbeddingService:
    def __init__(self):
        self.client = get_chroma_client()

    def _collection_name(self, doc_id: str) -> str:
        return f"doc_{doc_id.replace('-', '_')}"

    def store_chunks(self, doc_id: str, chunks: List[Dict[str, Any]]):
        if not chunks:
            return
        model = get_model()
        col_name = self._collection_name(doc_id)

        try:
            self.client.delete_collection(col_name)
        except Exception:
            pass

        collection = self.client.create_collection(
            name=col_name,
            metadata={"doc_id": doc_id},
        )

        texts = [c["text"] for c in chunks]
        embeddings = model.encode(texts, batch_size=32, show_progress_bar=False).tolist()

        ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "chunk_index": i,
                "page_number": c.get("page_number", 1),
                "start_char": c.get("start_char", 0),
                "end_char": c.get("end_char", 0),
                "doc_id": doc_id,
            }
            for i, c in enumerate(chunks)
        ]

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        logger.info(f"Stored {len(chunks)} embeddings for doc {doc_id}")

    def semantic_search(self, doc_id: str, query: str, top_k: int = 5) -> List[Dict]:
        model = get_model()
        col_name = self._collection_name(doc_id)

        try:
            collection = self.client.get_collection(col_name)
        except Exception:
            logger.warning(f"Collection not found for doc {doc_id}")
            return []

        query_emb = model.encode([query]).tolist()
        results = collection.query(
            query_embeddings=query_emb,
            n_results=min(top_k, collection.count()),
            include=["documents", "metadatas", "distances"],
        )

        chunks = []
        for i, (doc, meta, dist) in enumerate(zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        )):
            score = max(0.0, 1.0 - dist)
            chunks.append({
                "chunk_id": results["ids"][0][i],
                "chunk_text": doc,
                "page_number": meta.get("page_number", 1),
                "relevance_score": round(score, 3),
                "document_id": doc_id,
                "chunk_index": meta.get("chunk_index", 0),
            })

        return sorted(chunks, key=lambda x: x["relevance_score"], reverse=True)

    def delete_collection(self, doc_id: str):
        try:
            self.client.delete_collection(self._collection_name(doc_id))
        except Exception:
            pass
