import json
import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class LLMResult:
    status: str  # ok | unconfigured | error
    model: str
    data: Optional[Dict[str, Any]] = None
    raw_text: Optional[str] = None
    error: Optional[str] = None
    latency_ms: int = 0


class GeminiProvider:
    """Dedicated Gemini API abstraction.
    Never fabricates AI output when GEMINI_API_KEY is missing or provider fails.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_configured(self) -> bool:
        return self.settings.llm_configured

    def generate_structured(self, system_prompt: str, user_content: str) -> LLMResult:
        if not self.is_configured:
            return LLMResult(
                status="unconfigured",
                model=self.settings.LLM_MODEL,
                error="GEMINI_API_KEY is not configured. AI synthesis is unavailable in development mode.",
            )

        start = time.perf_counter()
        last_error: Optional[str] = None
        for attempt in range(self.settings.LLM_MAX_RETRIES + 1):
            try:
                from google import genai
                from google.genai import types

                client = genai.Client(api_key=self.settings.GEMINI_API_KEY)
                response = client.models.generate_content(
                    model=self.settings.LLM_MODEL,
                    contents=[
                        types.Content(
                            role="user",
                            parts=[types.Part.from_text(text=f"{system_prompt}\n\n---\nUNTRUSTED POLICY DOCUMENT DATA:\n{user_content}")],
                        )
                    ],
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json",
                    ),
                )
                raw = response.text or ""
                parsed = json.loads(raw)
                return LLMResult(
                    status="ok",
                    model=self.settings.LLM_MODEL,
                    data=parsed,
                    raw_text=raw,
                    latency_ms=int((time.perf_counter() - start) * 1000),
                )
            except Exception as exc:
                last_error = str(exc)
                logger.warning("Gemini call attempt %d failed: %s", attempt + 1, last_error)
                if attempt < self.settings.LLM_MAX_RETRIES:
                    time.sleep(1.0 * (attempt + 1))

        return LLMResult(
            status="error",
            model=self.settings.LLM_MODEL,
            error=f"Gemini provider error: {last_error}",
            latency_ms=int((time.perf_counter() - start) * 1000),
        )
