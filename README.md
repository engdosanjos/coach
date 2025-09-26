# Coach de Vendas (com integração Ollama)

Agora o backend chama o Ollama de verdade.

## Rodar

1. cp .env.example .env
2. docker compose up -d --build
3. docker compose exec llm bash -lc "ollama pull gemma3:12b"

Backend: http://localhost:8000/docs  
Frontend: http://localhost:3000
