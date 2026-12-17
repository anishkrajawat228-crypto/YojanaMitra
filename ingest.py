"""Run once: python ingest.py
Loads scheme PDFs from data/, chunks them, embeds them, stores in a vector DB."""
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
import config
import vectorstore

def main():
    config.require_key()
    docs = PyPDFDirectoryLoader(config.DATA_DIR).load()
    if not docs:
        print("No PDFs found in data/. Add scheme PDFs first.")
        return
    splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=200)
    chunks = splitter.split_documents(docs)
    kind = vectorstore.build_store(chunks)
    print(f"Done. Stored {len(chunks)} chunks from {len(docs)} pages using {kind}.")

if __name__ == "__main__":
    main()
