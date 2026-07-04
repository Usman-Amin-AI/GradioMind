from typing import Iterator, List
import openai
from config import OPENAI_MODEL
from .base import LLMProvider, Message

class OpenAIProvider(LLMProvider):
    def __init__(self):
        self.api_key = openai.api_key or None
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required for OpenAIProvider")
        openai.api_key = self.api_key
        self.model = OPENAI_MODEL

    def generate(self, messages: List[Message]) -> Iterator[str]:
        response = openai.ChatCompletion.create(
            model=self.model,
            messages=messages,
            stream=True,
        )
        for event in response:
            if event.type == "error":
                raise RuntimeError(event.error)
            delta = event.choices[0].delta
            if "content" in delta:
                yield delta["content"]
