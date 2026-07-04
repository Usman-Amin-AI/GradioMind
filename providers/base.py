from abc import ABC, abstractmethod
from typing import Iterator, List, Dict

Message = Dict[str, str]

class LLMProvider(ABC):
    @abstractmethod
    def generate(self, messages: List[Message]) -> Iterator[str]:
        """Generate a streaming response from a list of messages."""
        raise NotImplementedError
