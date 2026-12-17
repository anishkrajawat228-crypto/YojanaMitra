"""The agent: Gemini decides which tool to call, we run it, and loop until it answers.
Built with LangChain tool calling (no LangGraph needed)."""
from langchain_core.messages import (SystemMessage, HumanMessage, AIMessage, ToolMessage)
from langchain_google_genai import ChatGoogleGenerativeAI
import config
from tools import search_scheme_documents

TOOLS = {t.name: t for t in [search_scheme_documents]}

def get_llm_with_tools():
    config.require_key()
    llm = ChatGoogleGenerativeAI(model=config.CHAT_MODEL, google_api_key=config.API_KEY)
    return llm.bind_tools(list(TOOLS.values()))   # tells Gemini which tools exist

def to_text(content):
    if isinstance(content, list):
        return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
    return content

def run_agent(llm_with_tools, system_prompt, history, max_steps=5):
    """history = list of {"role": "user"/"assistant", "content": "..."}"""
    messages = [SystemMessage(content=system_prompt)]
    for m in history:
        cls = HumanMessage if m["role"] == "user" else AIMessage
        messages.append(cls(content=m["content"]))

    for _ in range(max_steps):
        ai = llm_with_tools.invoke(messages)        # 1. ask Gemini
        messages.append(ai)
        if not ai.tool_calls:                       # 2. no tool needed -> final answer
            return to_text(ai.content)
        for call in ai.tool_calls:                  # 3. Gemini chose a tool -> run it
            try:
                result = TOOLS[call["name"]].invoke(call["args"])
            except Exception as e:
                result = f"Tool error: {e}"
            messages.append(ToolMessage(content=str(result),
                                        tool_call_id=call["id"], name=call["name"]))
        # 4. loop: Gemini now sees the tool result and continues
    return "Sorry, I could not finish. Please try rephrasing your question."


def stream_agent(llm_with_tools, system_prompt, history, max_steps=4):
    """Same loop as run_agent, but yields the answer piece by piece
    so the user sees text immediately instead of waiting for the full reply."""
    messages = [SystemMessage(content=system_prompt)]
    for m in history:
        cls = HumanMessage if m["role"] == "user" else AIMessage
        messages.append(cls(content=m["content"]))

    spoke = False
    for _ in range(max_steps):
        full = None
        for chunk in llm_with_tools.stream(messages):      # 1. Gemini streams its reply
            full = chunk if full is None else full + chunk
            text = to_text(chunk.content)
            if text:
                if spoke is None:
                    yield "\n\n"
                spoke = True
                yield text
        messages.append(full)
        if not full.tool_calls:                             # 2. no tool needed -> done
            return
        for call in full.tool_calls:                        # 3. run the chosen tool
            try:
                result = TOOLS[call["name"]].invoke(call["args"])
            except Exception as e:
                result = f"Tool error: {e}"
            messages.append(ToolMessage(content=str(result),
                                        tool_call_id=call["id"], name=call["name"]))
        if spoke:
            spoke = None                                    # add a gap before the next text
    yield "\n\nSorry, I could not finish. Please try rephrasing your question."
