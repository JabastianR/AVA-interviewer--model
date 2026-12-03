import os
import logging
from typing import List, Dict, Any, Optional

# ── Suppress the importlib.metadata slow-scan warning ──────────
# chromadb>=1.0 brings in kubernetes (36k+ files); setting these env vars
# prevents transformers from scanning ALL installed packages on startup.
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
# This is the key flag: tells transformers to skip importlib metadata scan
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")

logger = logging.getLogger(__name__)

class ChromaService:
    """
    ChromaDB retrieval service running in server mode with local fallback.
    Manages session-scoped vector collections and topic-focused semantic retrieval.
    """
    _instance: Optional["ChromaService"] = None

    def __init__(self):
        self.model_name = os.getenv("RAG_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
        logger.info(f"Loading embedding model: {self.model_name}")
        # Import here (top-level) is fine; heavy chromadb import deferred to _init_client
        from sentence_transformers import SentenceTransformer
        # local_files_only=True skips all HuggingFace Hub HTTP HEAD requests on startup.
        # The model must already be cached (it is, after first run).
        # Set HF_HUB_OFFLINE=0 in .env temporarily if you need to re-download the model.
        use_local = os.getenv("HF_HUB_OFFLINE", "1") == "1"
        self.embedder = SentenceTransformer(
            self.model_name,
            device="cpu",
            local_files_only=use_local,
        )
        self.client = None
        self.using_server = False   # True when connected to the ChromaDB container, False for the in-memory fallback
        self._init_client()

    def _init_client(self):
        try:
            import chromadb  # lazy — avoids kubernetes scan at module-load time
            host = os.getenv("CHROMA_SERVER_HOST", "localhost")
            port = int(os.getenv("CHROMA_SERVER_PORT", "8000"))
            self.client = chromadb.HttpClient(host=host, port=port)
            self.client.heartbeat()
            self.using_server = True
            logger.info(f"✅ Connected to ChromaDB Server at {host}:{port}")
        except Exception as e:
            logger.warning(f"⚠️ ChromaDB server unreachable ({e}). Initializing Ephemeral Client for local mode.")
            try:
                import chromadb
                self.using_server = False
                self.client = chromadb.EphemeralClient()
            except Exception as ex:
                logger.error(f"❌ Failed to initialize ChromaDB client: {ex}")
                self.client = None


    @classmethod
    def get_instance(cls) -> "ChromaService":
        if cls._instance is None:
            cls._instance = ChromaService()
        return cls._instance

    def _get_collection_name(self, session_id: str) -> str:
        # Chroma collection names must meet regex constraints: 3-63 chars, alphanumeric or underscores
        safe_id = "".join([c if c.isalnum() or c == "_" else "_" for c in session_id])
        name = f"session_{safe_id}"
        if len(name) > 63:
            name = name[:63]
        if len(name) < 3:
            name = name.ljust(3, "_")
        return name

    def create_session_collection(self, session_id: str):
        if not self.client:
            return None
        coll_name = self._get_collection_name(session_id)
        try:
            # Drop old collection if exists
            try:
                self.client.delete_collection(name=coll_name)
            except Exception:
                pass
            collection = self.client.create_collection(name=coll_name, metadata={"hnsw:space": "cosine"})
            return collection
        except Exception as e:
            logger.error(f"Error creating collection {coll_name}: {e}")
            return None

    def index_resume_chunks(self, session_id: str, chunks: List[str], metadatas: Optional[List[Dict[str, Any]]] = None) -> int:
        if not self.client or not chunks:
            return 0
        coll_name = self._get_collection_name(session_id)
        try:
            collection = self.client.get_or_create_collection(name=coll_name, metadata={"hnsw:space": "cosine"})
            embeddings = self.embedder.encode(chunks, convert_to_numpy=True).tolist()
            
            ids = [f"chunk_{i}" for i in range(len(chunks))]
            if metadatas is None:
                metadatas = [{"chunk_id": i} for i in range(len(chunks))]
                
            collection.add(
                embeddings=embeddings,
                documents=chunks,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Indexed {len(chunks)} chunks into Chroma collection '{coll_name}'")
            return len(chunks)
        except Exception as e:
            logger.error(f"Error indexing chunks in Chroma for session {session_id}: {e}")
            return 0

    def query_topic_context(self, session_id: str, query: str, top_k: int = 3) -> List[str]:
        if not self.client or not query.strip():
            return []
        coll_name = self._get_collection_name(session_id)
        try:
            try:
                collection = self.client.get_collection(name=coll_name)
            except Exception:
                # Collection does not exist (e.g. no resume uploaded for this session)
                return []

            query_embedding = self.embedder.encode([query], convert_to_numpy=True).tolist()
            results = collection.query(
                query_embeddings=query_embedding,
                n_results=top_k
            )
            docs = results.get("documents", [[]])[0]
            return docs
        except Exception as e:
            logger.debug(f"Chroma query omitted for session {session_id}: {e}")
            return []

    def delete_session_collection(self, session_id: str) -> bool:
        if not self.client:
            return False
        coll_name = self._get_collection_name(session_id)
        try:
            self.client.delete_collection(name=coll_name)
            logger.info(f"Deleted Chroma collection '{coll_name}'")
            return True
        except Exception as e:
            logger.warning(f"Failed to delete Chroma collection {coll_name}: {e}")
            return False
