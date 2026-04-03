"""
mycli/memory/embeddings.py
Phase 4 - RAG Context Retrieval using ChromaDB and Sentence-Transformers
"""

from __future__ import annotations

from pathlib import Path

try:
    import chromadb
    from sentence_transformers import SentenceTransformer
    HAS_RAG_DEPS = True
except ImportError:
    HAS_RAG_DEPS = False


class ProjectIndexer:
    def __init__(self, project_root: str | Path) -> None:
        self.project_root = Path(project_root).resolve()
        if HAS_RAG_DEPS:
            db_path = self.project_root / ".mycli" / "chroma_db"
            db_path.mkdir(parents=True, exist_ok=True)
            self.client = chromadb.PersistentClient(path=str(db_path))
            self.collection = self.client.get_or_create_collection(name="project_files")
            self.model = SentenceTransformer("all-MiniLM-L6-v2")

    def index_project(self) -> None:
        """Scan project files and update the embedding local store."""
        if not HAS_RAG_DEPS:
            return

        docs = []
        metadatas = []
        ids = []

        for filepath in self.project_root.rglob("*"):
            if filepath.is_dir() or any(p.startswith(".") for p in filepath.parts[len(self.project_root.parts):]):
                continue

            try:
                content = filepath.read_text(encoding="utf-8")
                if content.strip():
                    rel_path = str(filepath.relative_to(self.project_root))
                    docs.append(content)
                    metadatas.append({"path": rel_path})
                    ids.append(rel_path)
            except Exception:
                pass

        if docs:
            self.collection.upsert(
                documents=docs,
                metadatas=metadatas,
                ids=ids
            )

    def query(self, text: str, n_results: int = 3) -> list[str]:
        """Query for relevant code snippets using semantic search."""
        if not HAS_RAG_DEPS:
            return []

        results = self.collection.query(
            query_texts=[text],
            n_results=n_results
        )

        snippets = []
        if results and results.get("documents") and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                path = results["metadatas"][0][i]["path"]
                # Truncate doc to prevent blowing up the context window
                snippets.append(f"### Semantic Search Result: {path}\n```\n{doc[:1500]}...\n```")
        return snippets
