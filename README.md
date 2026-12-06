# Nova

Nova is an offline AI companion, built on LangGraph and Ollama, that will run on a robot. For now it is a text chatbot.

## Setup

Install [uv](https://docs.astral.sh/uv/), then from this folder:

```sh
uv sync            # installs Python 3.12 and the dependencies into .venv
uv run pytest      # runs the tests
uv run ruff check  # lints the code
```

## Chat with Nova

Start Ollama and pull the model once (`ollama pull qwen3.5:9b`), then:

```sh
uv run nova
```

Type `/quit` (or press Ctrl+C / Ctrl+D) to leave. Each run starts a fresh conversation.
To use a different model or Ollama server, set `NOVA_MODEL` or `NOVA_OLLAMA_URL`.
Thinking is off so replies start quickly; set `NOVA_THINK=1` to turn it on.
