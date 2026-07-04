# GradioMind

**GradioMind** is a polished Gradio chatbot designed for real-world deployment. It combines a modern assistant UI with pluggable LLM providers, persistent multi-user chat history, streaming responses, and a moderation layer for safe output.

---

## 🚀 Features

- Pluggable providers: `OpenAI` and `Ollama`
- Persistent SQLite chat history per session
- Streaming token-by-token assistant responses
- Stop generation and regenerate controls
- Basic input/output moderation with flagged logging
- Docker deployment support
- GitHub Actions CI for linting and tests

---

## 📦 Project Structure

- `app.py` — app launcher
- `bot.py` — chat logic, UI layout, streaming callbacks
- `config.py` — environment-based configuration
- `persistence.py` — SQLite chat storage
- `providers/` — provider abstraction and implementations
- `moderation.py` — prompt injection and output safety scanning
- `Dockerfile` — container deployment
- `.github/workflows/python-ci.yml` — CI pipeline
- `requirements.txt` — pinned dependencies
- `README.md` — project documentation

---

## 🛠️ Setup

1. Clone the repository:

```bash
git clone <repo-url>
cd GradioMind
```

2. Copy `.env.example` to `.env` and configure environment variables.

3. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

4. Run the app:

```bash
python app.py
```

5. Open the Gradio URL shown in the terminal.

---

## 🔧 Environment Variables

Use `.env` to configure these values:

- `LLM_PROVIDER` — `openai` or `ollama`
- `OPENAI_API_KEY` — required for `openai`
- `OPENAI_MODEL` — e.g. `gpt-3.5-turbo`
- `OLLAMA_MODEL` — local model name for Ollama
- `OLLAMA_HOST` — Ollama server URL
- `GRADIOMIND_DB_PATH` — SQLite file path
- `GRADIO_SERVER_NAME` — `0.0.0.0` or `127.0.0.1`
- `GRADIO_SERVER_PORT` — port number to expose
- `GRADIO_SHARE` — `true` or `false`
- `GRADIO_DEBUG` — `true` or `false`
- `GRADIO_AUTH_ENABLED` — `true` to enable auth
- `GRADIO_AUTH_USERNAME` / `GRADIO_AUTH_PASSWORD` — single auth user
- `GRADIO_AUTH_USERS` — comma-separated `user:password` pairs
- `OPENAI_MODERATION_MODEL` — e.g. `omni-moderation-latest`

> Note: `GRADIO_SHARE=true` requires `GRADIO_AUTH_ENABLED=true`.

---

## 🧪 Testing

Run unit tests with:

```bash
pytest
```

---

## 🐳 Docker Deployment

Build the Docker image:

```bash
docker build -t gradiomind .
```

Run the container:

```bash
docker run --rm -p 7860:7860 \
  -e OPENAI_API_KEY="$OPENAI_API_KEY" \
  -e LLM_PROVIDER=openai \
  -e GRADIO_AUTH_ENABLED=true \
  -e GRADIO_AUTH_USERNAME=admin \
  -e GRADIO_AUTH_PASSWORD=strongpassword \
  gradiomind
```

---

## ✅ CI / GitHub Actions

The repository includes a workflow that runs on every push. It performs:

- `python -m pip install -r requirements.txt`
- `python -m ruff check .`
- `pytest`

---

## 📝 Moderation & Logging

- Input is scanned for prompt injection patterns
- Generated text is scanned for disallowed content
- Flagged interactions are saved to `flagged/log.csv`

---

## 💡 Notes

- Keep secrets out of source control.
- Use `.env` or environment variables for sensitive values.
- If you want local deployment with `OLLAMA`, point `OLLAMA_HOST` to your Ollama server.
