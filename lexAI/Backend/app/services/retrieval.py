import logging
from typing import List, Dict, Any
from rank_bm25 import BM25Okapi

from app.services.embeddings import EmbeddingService

logger = logging.getLogger(__name__)


def reciprocal_rank_fusion(
    semantic: List[Dict], keyword: List[Dict], k: int = 60
) -> List[Dict]:
    scores: Dict[str, float] = {}
    chunk_map: Dict[str, Dict] = {}

    for rank, chunk in enumerate(semantic):
        cid = chunk["chunk_id"]
        scores[cid] = scores.get(cid, 0) + 1 / (k + rank + 1)
        chunk_map[cid] = chunk

    for rank, chunk in enumerate(keyword):
        cid = chunk["chunk_id"]
        scores[cid] = scores.get(cid, 0) + 1 / (k + rank + 1)
        chunk_map[cid] = chunk

    merged = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    result = []
    for cid, score in merged:
        c = dict(chunk_map[cid])
        c["relevance_score"] = round(score, 4)
        result.append(c)
    return result


class RetrievalService:
    def __init__(self):
        self.emb = EmbeddingService()

    def retrieve(
        self,
        doc_id: str,
        all_chunks: List[Dict[str, Any]],
        query: str,
        top_k: int = 6,
    ) -> List[Dict[str, Any]]:
        # Semantic
        semantic = self.emb.semantic_search(doc_id, query, top_k=top_k * 2)

        # BM25 keyword search
        keyword = self._bm25_search(all_chunks, query, top_k=top_k * 2, doc_id=doc_id)

        # Hybrid merge via RRF
        merged = reciprocal_rank_fusion(semantic, keyword)
        return merged[:top_k]

    def _bm25_search(
        self, chunks: List[Dict], query: str, top_k: int, doc_id: str
    ) -> List[Dict]:
        if not chunks:
            return []
        tokenized = [c["text"].lower().split() for c in chunks]
        bm25 = BM25Okapi(tokenized)
        query_tokens = query.lower().split()
        scores = bm25.get_scores(query_tokens)

        indexed = sorted(
            enumerate(scores), key=lambda x: x[1], reverse=True
        )[:top_k]

        results = []
        for rank, (idx, score) in enumerate(indexed):
            if score <= 0:
                continue
            c = chunks[idx]
            results.append({
                "chunk_id": f"{doc_id}_{idx}",
                "chunk_text": c["text"],
                "page_number": c.get("page_number", 1),
                "relevance_score": round(float(score), 3),
                "document_id": doc_id,
                "chunk_index": idx,
            })
        return results
