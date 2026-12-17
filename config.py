import os
from dotenv import load_dotenv

load_dotenv()  # reads .env file into environment variables

API_KEY = os.getenv("GOOGLE_API_KEY")
CHAT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
EMBED_MODEL = "models/gemini-embedding-001"
CHROMA_DIR = "chroma_db"
DATA_DIR = "data"

def require_key():
    if not API_KEY:
        raise RuntimeError("GOOGLE_API_KEY is missing. Add it to your .env file.")
