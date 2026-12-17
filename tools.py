"""Tools the agent can call."""
import json
import os
from langchain_core.tools import tool
import vectorstore

_DB = None

def _get_db():
    global _DB
    if _DB is None:
        _DB = vectorstore.load_store()   # load once, reuse after
    return _DB

@tool
def search_scheme_documents(query: str) -> str:
    """Search official scheme documents for details like benefits,
    required documents, eligibility and how to apply."""
    try:
        results = _get_db().similarity_search(query, k=4)
    except Exception as e:
        return f"Search failed: {e}"
    if not results:
        return "No relevant information found in the documents."
    return "\n\n".join(
        f"[Source: {r.metadata.get('source','?')}, page {r.metadata.get('page','?')}]\n{r.page_content}"
        for r in results
    )

def find_schemes(p):
    """Return the schemes that match a profile (a dict from the sidebar).
    Rules come from schemes_rules.json and extra_schemes.json."""
    schemes = []
    for path in ("schemes_rules.json", "extra_schemes.json"):
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                schemes += json.load(f)["schemes"]
    matches = []
    for s in schemes:
        if "min_age" in s and p["age"] < s["min_age"]: continue
        if "max_age" in s and p["age"] > s["max_age"]: continue
        if "max_income" in s and p["income"] > s["max_income"]: continue
        if "states" in s and p["state"] not in s["states"]: continue
        if any(k in s and p[k] not in s[k] for k in ("gender", "occupation", "category", "area")): continue
        if s.get("bpl") and not p["bpl"]: continue
        if s.get("disability") and not p["disability"]: continue
        if "min_class12" in s:
            need = s["min_class12"].get(p["board"])
            if need is None or p["class12"] is None or p["class12"] < need: continue
        matches.append(s)
    return matches
