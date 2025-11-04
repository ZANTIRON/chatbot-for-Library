import os
import asyncio
from typing import Optional
import logging

logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")


class LLMAdapter:
    """Adapter that calls OpenAI ChatCompletion if configured.

    If no OPENAI_API_KEY is present, methods will raise RuntimeError.
    """

    def __init__(self, api_key: Optional[str] = None):
        try:
            import openai
        except Exception:
            openai = None

        self.openai = openai
        self.api_key = api_key or OPENAI_API_KEY

        if self.openai and self.api_key:
            self.openai.api_key = self.api_key

    async def chat(self, user_message: str, system_prompt: Optional[str] = None) -> str:
        if not self.openai or not self.api_key:
            raise RuntimeError("OpenAI not configured. Set OPENAI_API_KEY and install openai package.")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_message})

        # openai.ChatCompletion does not have an async client in the package, run in executor
        loop = asyncio.get_event_loop()

        def _call():
            logger.debug("Calling OpenAI ChatCompletion")
            resp = self.openai.ChatCompletion.create(
                model="gpt-4o-mini" if hasattr(self.openai, "ChatCompletion") else "gpt-3.5-turbo",
                messages=messages,
                max_tokens=512,
                temperature=0.2,
            )
            # response shapes may vary; be defensive
            try:
                return resp["choices"][0]["message"]["content"]
            except Exception:
                return str(resp)

        return await loop.run_in_executor(None, _call)
