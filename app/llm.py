from typing import Optional

from google import genai
from google.genai import types

from config.settings import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

class LLMClient:
    """Thin Gemini client used by the agent."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.api_key = api_key or settings.google_api_key
        self.model = model or settings.llm_model

        if not self.api_key:
            raise ValueError(
                "GOOGLE_API_KEY is missing. Set it in the project .env file."
            )

        self.client = genai.Client(api_key=self.api_key)

    def complete(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
    ) -> str:
        """
        Send a prompt to Gemini and return plain text.
        """
        logger.info("Calling Gemini model: %s", self.model)

        config = None
        if system_instruction:
            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
            )

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=config,
        )

        text = (response.text or "").strip()
        if not text:
            raise RuntimeError("Gemini returned an empty reponse.")
        return text

def get_llm_client() -> LLMClient:
    return LLMClient()
