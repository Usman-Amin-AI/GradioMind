import json
import subprocess
from typing import Iterator, List
from config import OLLAMA_MODEL
from .base import LLMProvider, Message

class OllamaProvider(LLMProvider):
    def __init__(self):
        self.model = OLLAMA_MODEL

    def generate(self, messages: List[Message]) -> Iterator[str]:
        process = subprocess.Popen(
            ["ollama", "chat", self.model, "--json"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        assert process.stdin is not None
        process.stdin.write(json.dumps({"messages": messages}))
        process.stdin.close()

        assert process.stdout is not None
        for line in process.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue

            if "error" in event:
                raise RuntimeError(event["error"])

            if event.get("type") == "response.create":
                content = event.get("response", {}).get("content")
                if content:
                    yield content

        return_code = process.wait()
        if return_code != 0:
            stderr = process.stderr.read() if process.stderr else ""
            raise RuntimeError(f"Ollama process exited with code {return_code}: {stderr}")
