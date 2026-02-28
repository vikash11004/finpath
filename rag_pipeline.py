"""
rag_pipeline.py — RAG Pipeline for FinPath AI

Handles document loading, chunking, embedding, FAISS index management,
and context retrieval for the Retrieval-Augmented Generation system.

Author : FinPath AI Team
Version: 1.0.0
"""

import os
import logging
from pathlib import Path
from typing import List, Optional

from langchain_community.document_loaders import TextLoader, DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

# ---------------------------------------------------------------------------
# Logging Configuration
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
FAISS_INDEX_DIR = BASE_DIR / "faiss_index"

EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
RETRIEVAL_K = 4


# ---------------------------------------------------------------------------
# Document Loading
# ---------------------------------------------------------------------------
def load_documents(data_dir: Path = DATA_DIR) -> list:
    """
    Load all .txt knowledge files from the data directory.

    Returns
    -------
    list[Document]
        List of LangChain Document objects with page_content and metadata.
    """
    if not data_dir.exists():
        logger.error("Data directory not found: %s", data_dir)
        raise FileNotFoundError(f"Data directory not found: {data_dir}")

    txt_files = list(data_dir.glob("*.txt"))
    if not txt_files:
        logger.warning("No .txt files found in %s", data_dir)
        return []

    loader = DirectoryLoader(
        str(data_dir),
        glob="*.txt",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
        show_progress=True,
    )
    documents = loader.load()
    logger.info("Loaded %d document(s) from %s", len(documents), data_dir)
    return documents


# ---------------------------------------------------------------------------
# Document Splitting / Chunking
# ---------------------------------------------------------------------------
def split_documents(documents: list, chunk_size: int = CHUNK_SIZE, chunk_overlap: int = CHUNK_OVERLAP) -> list:
    """
    Split documents into smaller chunks while preserving section structure.

    Parameters
    ----------
    documents : list[Document]
        Raw LangChain documents.
    chunk_size : int
        Maximum characters per chunk.
    chunk_overlap : int
        Overlap between consecutive chunks.

    Returns
    -------
    list[Document]
        Chunked documents.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
        keep_separator=True,
    )
    chunks = splitter.split_documents(documents)
    logger.info("Split into %d chunk(s) (chunk_size=%d, overlap=%d)", len(chunks), chunk_size, chunk_overlap)
    return chunks


# ---------------------------------------------------------------------------
# Embeddings
# ---------------------------------------------------------------------------
def create_embeddings(model_name: str = EMBEDDING_MODEL_NAME) -> HuggingFaceEmbeddings:
    """
    Instantiate the HuggingFace sentence-transformer embedding model.

    Returns
    -------
    HuggingFaceEmbeddings
        Embedding model instance.
    """
    embeddings = HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    logger.info("Embedding model loaded: %s", model_name)
    return embeddings


# ---------------------------------------------------------------------------
# FAISS Vector Store — Build / Save / Load
# ---------------------------------------------------------------------------
def build_vector_store(chunks: list, embeddings: HuggingFaceEmbeddings) -> FAISS:
    """
    Build a FAISS vector store from document chunks and embeddings.

    Parameters
    ----------
    chunks : list[Document]
        Chunked documents.
    embeddings : HuggingFaceEmbeddings
        Embedding model.

    Returns
    -------
    FAISS
        In-memory FAISS vector store.
    """
    if not chunks:
        logger.error("Cannot build vector store from empty chunk list.")
        raise ValueError("No document chunks provided to build vector store.")

    vector_store = FAISS.from_documents(chunks, embeddings)
    logger.info("FAISS vector store built with %d vectors.", len(chunks))
    return vector_store


def save_vector_store(vector_store: FAISS, index_dir: Path = FAISS_INDEX_DIR) -> None:
    """
    Persist the FAISS vector store to disk.
    """
    index_dir.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(index_dir))
    logger.info("FAISS index saved to %s", index_dir)


def load_vector_store(embeddings: HuggingFaceEmbeddings, index_dir: Path = FAISS_INDEX_DIR) -> Optional[FAISS]:
    """
    Load a previously saved FAISS vector store from disk.

    Returns
    -------
    FAISS | None
        The loaded vector store, or None if not found.
    """
    index_file = index_dir / "index.faiss"
    if not index_file.exists():
        logger.warning("FAISS index not found at %s — will need to rebuild.", index_dir)
        return None

    vector_store = FAISS.load_local(
        str(index_dir),
        embeddings,
        allow_dangerous_deserialization=True,
    )
    logger.info("FAISS index loaded from %s", index_dir)
    return vector_store


# ---------------------------------------------------------------------------
# Context Retrieval
# ---------------------------------------------------------------------------
def retrieve_context(query: str, vector_store: FAISS, k: int = RETRIEVAL_K) -> str:
    """
    Retrieve the top-k most relevant chunks for a given query.

    Parameters
    ----------
    query : str
        User question / search query.
    vector_store : FAISS
        Active FAISS vector store.
    k : int
        Number of chunks to retrieve.

    Returns
    -------
    str
        Concatenated context string from retrieved chunks.
        Returns a fallback message if no relevant context is found.
    """
    if not query or not query.strip():
        return ""

    try:
        results = vector_store.similarity_search(query, k=k)
    except Exception as exc:
        logger.error("FAISS retrieval failed: %s", exc)
        return ""

    if not results:
        logger.info("No relevant chunks found for query: %s", query[:80])
        return ""

    context_parts: List[str] = []
    for i, doc in enumerate(results, start=1):
        source = Path(doc.metadata.get("source", "unknown")).stem
        context_parts.append(
            f"--- Chunk {i} [source: {source}] ---\n{doc.page_content}"
        )

    context = "\n\n".join(context_parts)
    logger.info("Retrieved %d chunk(s) for query: %s", len(results), query[:80])
    return context


# ---------------------------------------------------------------------------
# Orchestrator — Initialise / Get-or-Build Vector Store
# ---------------------------------------------------------------------------
def initialize_vector_store() -> FAISS:
    """
    High-level initialiser: loads the existing FAISS index from disk,
    or builds it from scratch if missing.

    Returns
    -------
    FAISS
        Ready-to-query vector store.
    """
    embeddings = create_embeddings()

    # Try loading existing index first (avoid rebuilding on every run)
    vector_store = load_vector_store(embeddings)
    if vector_store is not None:
        return vector_store

    # Build from scratch
    logger.info("Building FAISS index from knowledge files …")
    documents = load_documents()
    if not documents:
        raise RuntimeError(
            "No knowledge documents found in the data directory. "
            "Please add .txt files to the /data folder and restart."
        )
    chunks = split_documents(documents)
    vector_store = build_vector_store(chunks, embeddings)
    save_vector_store(vector_store)
    return vector_store


# ---------------------------------------------------------------------------
# CLI convenience — rebuild index manually
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("🔄 Building / rebuilding FAISS index …")
    vs = initialize_vector_store()
    print("✅ FAISS index ready.")

    # Quick smoke test
    test_query = "How to open a savings account?"
    ctx = retrieve_context(test_query, vs)
    print(f"\n📄 Test query: {test_query}")
    print(f"📦 Retrieved context length: {len(ctx)} chars")
    print(ctx[:500] if ctx else "(empty)")
