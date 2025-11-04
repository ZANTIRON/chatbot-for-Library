import os
import re
import httpx
import logging
from typing import Optional
from models import ChatRequest, ChatResponse
from adapters import LLMAdapter

logger = logging.getLogger(__name__)

LIBRARY_API_BASE = os.environ.get("LIBRARY_API_BASE")


async def call_backend(path: str, method: str = "GET", json: Optional[dict] = None, params: Optional[dict] = None):
    """Helper to call the existing MEAN backend if configured."""
    if not LIBRARY_API_BASE:
        return None

    url = LIBRARY_API_BASE.rstrip("/") + "/" + path.lstrip("/")
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.request(method, url, json=json, params=params)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.exception("Backend call failed: %s %s", method, url)
            return {"error": str(e)}


def _simple_reply(text: str) -> str:
    text = text.lower()
    # greetings
    if re.search(r"\bhello|hi|hey\b", text):
        return "Hello! I can help with searching books, borrowing, returning, and account info. What would you like to do?"

    if re.search(r"\bsearch|find|look for|available\b", text):
        return "Sure — tell me the book title or author you want to find."

    if re.search(r"\bborrow|take|lend me|issue\b", text):
        return "Tell me which book you'd like to borrow and I'll try to process the request. Include the full title if possible."

    if re.search(r"\breturn|give back|hand over\b", text):
        return "Please provide the title of the book you want to return and I'll mark it returned."

    if re.search(r"\bprofile|my details|edit profile\b", text):
        return "You can update your profile from your account page. Tell me what you'd like to change (name, email, password)."

    if re.search(r"\blimit|how many|max borrow\b", text):
        return f"Users may have a borrow limit. The application default (env) is {os.environ.get('MAX_BORROW_LIMIT','5')} books."

    return "I didn't fully understand. You can ask me to search books, borrow, return, or show your borrowed books."


async def rule_based_handler(req: ChatRequest) -> ChatResponse:
    text = req.message.strip()

    # If backend is configured, try simple intent extraction for search/borrow/return
    if LIBRARY_API_BASE:
        # search by title
        m = re.search(r"['\"](?P<title>[^'\"]+)['\"]", text)
        if m:
            title = m.group("title")
            data = await call_backend(f"api/books/search", params={"q": title})
            if data is None:
                return ChatResponse(reply="Backend not configured or unreachable.")
            if data.get("error"):
                return ChatResponse(reply=f"Error querying backend: {data['error']}")
            # expect list of books
            books = data if isinstance(data, list) else data.get("books") or []
            if not books:
                return ChatResponse(reply=f"I couldn't find any books matching '{title}'.")
            lines = [f"{b.get('title')} — {b.get('author','unknown')} (id: {b.get('_id', b.get('id','?'))})" for b in books[:10]]
            return ChatResponse(reply="Found these books:\n" + "\n".join(lines), meta={"results": books})

        # borrow intent
        if re.search(r"\bborrow|issue|lend me|take\b", text):
            # try extract title
            if m:
                book_title = m.group("title")
                payload = {"user_id": req.user_id, "title": book_title}
                data = await call_backend("api/transactions/borrow", method="POST", json=payload)
                if data and data.get("error"):
                    return ChatResponse(reply=f"Could not borrow book: {data['error']}")
                return ChatResponse(reply=f"Borrow request processed: {data}", meta={"backend": data})
            return ChatResponse(reply="Please tell me the exact title (in quotes) of the book you want to borrow.")

        # return intent
        if re.search(r"\breturn|give back|hand over\b", text):
            if m:
                book_title = m.group("title")
                payload = {"user_id": req.user_id, "title": book_title}
                data = await call_backend("api/transactions/return", method="POST", json=payload)
                if data and data.get("error"):
                    return ChatResponse(reply=f"Could not return book: {data['error']}")
                return ChatResponse(reply=f"Return processed: {data}", meta={"backend": data})
            return ChatResponse(reply="Please tell me the title of the book you'd like to return (in quotes).")

    # fallback simple replies
    return ChatResponse(reply=_simple_reply(text))


async def llm_handler(req: ChatRequest) -> ChatResponse:
    adapter = LLMAdapter()
    system = (
        "You are a helpful assistant for a Library Management application. Provide concise, actionable replies. "
        "If a user asks to search/borrow/return a book and backend is available, advise how to include the title in quotes so the rule system can process it." 
    )
    try:
        text = await adapter.chat(req.message, system_prompt=system)
        return ChatResponse(reply=text)
    except Exception as e:
        logger.exception("LLM handler error")
        return ChatResponse(reply=f"LLM error: {e}")


async def handle_chat(req: ChatRequest) -> ChatResponse:
    """Main dispatcher. mode: 'rule' or 'llm'"""
    mode = (req.mode or "rule").lower()
    if mode == "llm":
        return await llm_handler(req)
    return await rule_based_handler(req)
