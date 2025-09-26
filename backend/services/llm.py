import os, json, requests

SYSTEM_PROMPT = """Você é um coach de vendas B2B industrial da Dos Anjos Engenharia.
Seja curto, prático e consultivo. Use SPIN/AIDA/Cialdini/Challenger quando apropriado.
Responda SEMPRE em JSON no schema:
{
 "call_id": "...",
 "coach": {"insight": "...", "framework": ["..."], "tactic": "..."},
 "suggestions": {
   "openers": ["...","..."],
   "value_drops": ["...","..."],
   "next_question": "...",
   "objection_handling": ["...","..."]
 },
 "service_mapping": [{"pain":"...","service":"..."}],
 "notes_for_script": ["...","..."]
}
Foque em: laudos estruturais, SPDA/AVCB, NR-12/NR-35, execução sem-parada e cases.
"""

OLLAMA_URL = os.getenv("LLM_BASE_URL","http://localhost:11434")
OLLAMA_MODEL = os.getenv("LLM_MODEL","gemma3:12b")

def generate_coach_output(call_id, history, snippets, services, last_utt):
    # Prepare context
    ctx = {
        "history": history,
        "snippets": snippets,
        "services": services,
        "last_utterance": last_utt
    }
    prompt = SYSTEM_PROMPT + "\nContexto:\n" + json.dumps(ctx, ensure_ascii=False, indent=2)

    try:
        resp = requests.post(f"{OLLAMA_URL}/api/generate",
                             json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
                             timeout=120)
        resp.raise_for_status()
        data = resp.json()
        text = data.get("response") or ""
        # Attempt to parse JSON from response
        start = text.find("{")
        end = text.rfind("}")
        if start>=0 and end>start:
            parsed = json.loads(text[start:end+1])
            return parsed
        return {"call_id": call_id, "coach":{"insight":"Falha ao parsear","framework":[],"tactic":""},
                "suggestions":{},"service_mapping":[],"notes_for_script":[text[:200]]}
    except Exception as e:
        return {"call_id": call_id, "coach":{"insight":"Erro no Ollama","framework":[],"tactic":""},
                "suggestions":{},"service_mapping":[],"notes_for_script":[str(e)]}
