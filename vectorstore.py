"""Vector database helper.
Uses FAISS when it works on this computer. If FAISS is blocked or missing,
it falls back to LangChain's built-in InMemoryVectorStore (saved to a JSON file)."""
from langchain_google_genai import GoogleGenerativeAIEmbeddings
import time
import config

FAISS_DIR = "faiss_index"
JSON_FILE = "vector_store.json"

def get_embeddings():
    return GoogleGenerativeAIEmbeddings(
        model=config.EMBED_MODEL, google_api_key=config.API_KEY
    )

def _faiss_works():
    try:
        import faiss  # noqa: F401
        return True
    except Exception:
        return False

USE_FAISS = _faiss_works()

BATCH_SIZE = 40      # chunks embedded per request group
WAIT_SECONDS = 20    # pause between batches (free tier: 100 requests/minute)

def _add_with_retry(db, batch):
    """Add a batch; if Google says 'rate limit', wait and try again."""
    for attempt in range(6):
        try:
            db.add_documents(batch)
            return
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                print(f"  Rate limit hit. Waiting 60 seconds (try {attempt + 1}/6)...")
                time.sleep(60)
            else:
                raise
    raise RuntimeError("Still rate-limited after 6 tries. Try again in a few minutes.")

def build_store(chunks, embeddings=None, wait=WAIT_SECONDS):
    embeddings = embeddings or get_embeddings()
    if USE_FAISS:
        import faiss
        from langchain_community.vectorstores import FAISS
        from langchain_community.docstore.in_memory import InMemoryDocstore
        dim = len(embeddings.embed_query("test"))
        db = FAISS(embeddings, faiss.IndexFlatL2(dim), InMemoryDocstore(), {})
        kind = "FAISS"
    else:
        from langchain_core.vectorstores import InMemoryVectorStore
        db = InMemoryVectorStore(embeddings)
        kind = "InMemoryVectorStore"

    total = len(chunks)
    for i in range(0, total, BATCH_SIZE):
        _add_with_retry(db, chunks[i:i + BATCH_SIZE])
        print(f"  Embedded {min(i + BATCH_SIZE, total)}/{total} chunks")
        if i + BATCH_SIZE < total:
            time.sleep(wait)

    if USE_FAISS:
        db.save_local(FAISS_DIR)
    else:
        db.dump(JSON_FILE)
    return kind

def load_store(embeddings=None):
    embeddings = embeddings or get_embeddings()
    if USE_FAISS:
        from langchain_community.vectorstores import FAISS
        return FAISS.load_local(FAISS_DIR, embeddings,
                                allow_dangerous_deserialization=True)
    from langchain_core.vectorstores import InMemoryVectorStore
    return InMemoryVectorStore.load(JSON_FILE, embeddings)
