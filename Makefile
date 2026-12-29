.PHONY: up down fetch extract parse load chunk index eval eval-guard eval-multi eval-answers smoke test lint models

up:
	docker compose up -d --wait db

down:
	docker compose down

models:
	ollama pull bge-m3
	ollama pull qwen3.5:4b
	ollama pull hf.co/speakleash/Bielik-4.5B-v3.0-Instruct-GGUF:Q8_0

fetch:
	uv run lex-agent fetch

extract:
	uv run lex-agent extract

parse:
	uv run lex-agent parse

load:
	uv run lex-agent load

chunk:
	uv run lex-agent chunk

index:
	uv run lex-agent index

eval:
	uv run lex-agent eval

eval-guard:
	uv run lex-agent eval-guard

eval-multi:
	uv run lex-agent eval-multi

eval-answers:
	uv run lex-agent eval-answers

smoke:
	uv run lex-agent smoke

test:
	uv run pytest -q

lint:
	uv run ruff check . && uv run ruff format --check .
