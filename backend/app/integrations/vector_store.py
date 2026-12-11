from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass
class RetrievedPassage:
    chunk_id: str
    text: str
    policy_id: str
    version_id: str
    page_number: int
    section_reference: str
    source_url: str
    score: float


class BaseVectorStore(ABC):
    @abstractmethod
    def index_clauses(self, policy_id: str, version_id: str, source_url: str, clauses: List[Dict[str, Any]]) -> int:
        raise NotImplementedError

    @abstractmethod
    def query(self, query_text: str, policy_id: str, top_k: int = 3) -> List[RetrievedPassage]:
        raise NotImplementedError


class ChromaVectorStore(BaseVectorStore):
    """Chroma-backed evidence store with page-level and section-level metadata."""

    def __init__(self, persist_directory: str = "./chroma_data", collection_name: str = "policy_clauses"):
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        self._collection = None

    def _get_collection(self):
        if self._collection is None:
            import chromadb

            client = chromadb.PersistentClient(path=self.persist_directory)
            self._collection = client.get_or_create_collection(name=self.collection_name)
        return self._collection

    def index_clauses(self, policy_id: str, version_id: str, source_url: str, clauses: List[Dict[str, Any]]) -> int:
        col = self._get_collection()
        ids, docs, metas = [], [], []
        for idx, c in enumerate(clauses):
            ids.append(f"{version_id}_c{idx}")
            docs.append(c["clause_text"])
            metas.append({
                "policy_id": policy_id,
                "version_id": version_id,
                "page_number": int(c.get("page_number", 1)),
                "section_reference": str(c.get("section_heading", "General")),
                "source_url": source_url,
            })
        if ids:
            col.upsert(ids=ids, documents=docs, metadatas=metas)
        return len(ids)

    def query(self, query_text: str, policy_id: str, top_k: int = 3) -> List[RetrievedPassage]:
        col = self._get_collection()
        res = col.query(query_texts=[query_text], n_results=top_k, where={"policy_id": policy_id})
        passages: List[RetrievedPassage] = []
        ids = res.get("ids", [[]])[0]
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        dists = res.get("distances", [[]])[0]
        for cid, doc, meta, dist in zip(ids, docs, metas, dists):
            passages.append(
                RetrievedPassage(
                    chunk_id=cid,
                    text=doc,
                    policy_id=meta["policy_id"],
                    version_id=meta["version_id"],
                    page_number=int(meta["page_number"]),
                    section_reference=meta["section_reference"],
                    source_url=meta["source_url"],
                    score=round(max(0.0, 1.0 - float(dist)), 4),
                )
            )
        return passages
