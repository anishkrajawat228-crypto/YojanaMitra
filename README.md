# YojanaMitra
AI assistant that finds government schemes a citizen qualifies for.

## Setup
1. `python -m venv .venv` then activate it
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and add your Gemini key (Google AI Studio)
4. Put scheme PDFs in `data/`
5. `python ingest.py`
6. `streamlit run app.py`
