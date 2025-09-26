
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Literal, Dict, Any, List, Tuple
import os, sqlite3, json, time, requests, glob, re

DB_URL = os.getenv("DB_URL", "sqlite:////app/db/coach.sqlite")
DB_PATH = DB_URL.split("sqlite:///")[-1]
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
conn = sqlite3.connect(DB_PATH, check_same_thread=False)

# --- DB bootstrap ---
conn.execute("CREATE TABLE IF NOT EXISTS companies(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, phone TEXT, industry TEXT);")
conn.execute("CREATE TABLE IF NOT EXISTS contacts(id INTEGER PRIMARY KEY AUTOINCREMENT, company_id INTEGER, name TEXT, role TEXT, phone TEXT, email TEXT, FOREIGN KEY(company_id) REFERENCES companies(id));")
conn.execute("CREATE TABLE IF NOT EXISTS calls(id TEXT PRIMARY KEY, company_id INTEGER, contact_id INTEGER, started_at REAL, meta TEXT);")
conn.execute("CREATE TABLE IF NOT EXISTS turns(id INTEGER PRIMARY KEY AUTOINCREMENT, call_id TEXT, ts REAL, speaker TEXT, text TEXT);")
conn.execute("CREATE TABLE IF NOT EXISTS coach_outputs(id INTEGER PRIMARY KEY AUTOINCREMENT, call_id TEXT, payload TEXT, created_at REAL);")
conn.commit()

def q(sql: str, params=()):
    cur = conn.execute(sql, params)
    conn.commit()
    return cur

# --- Models ---
class CompanyIn(BaseModel):
    name: str
    phone: Optional[str] = ""
    industry: Optional[str] = ""

class ContactIn(BaseModel):
    company_id: int
    name: str
    role: Literal["recepcao","influenciador","decisor","desconhecido"] = "desconhecido"
    phone: Optional[str] = ""
    email: Optional[str] = ""

class StartCallIn(BaseModel):
    call_id: str
    company_id: int
    contact_id: Optional[int] = None
    meta: Dict[str, Any] = {}

class TurnIn(BaseModel):
    call_id: str
    timestamp: float
    speaker: Literal["cliente","vendedor"]
    text: str
    lang: str = "pt-BR"

# --- LLM config ---
OLLAMA = os.getenv("LLM_BASE_URL","http://llm:11434")
MODEL  = os.getenv("LLM_MODEL","qwen2.5:3b-instruct")

SYSTEM_PROMPT = """
Você é João dos Anjos, Engenheiro Civil e de Segurança, especialista em serviços de Engenharia Industrial (Dos Anjos Engenharia).
Coach de Vendas B2B industrial, com domínio de SPIN Selling, AIDA, Challenger Sale e Cialdini.
Leu os principais best-sellers de vendas/persuasão/negociação/negócios.
Foco nos serviços da Dos Anjos e no pacote de entrada: inspeção predial, análise das estruturas, classificação de risco e priorização.
Saída OBRIGATÓRIA: SOMENTE JSON UTF-8 válido, sem texto fora do JSON.
As chaves devem ser exatamente: coach, suggestions, service_mapping, notes_for_script.
Estrutura mínima:
{
  "coach": {"insight":"", "framework":[], "tactic":""},
  "suggestions": {"openers":[], "value_drops":[], "next_question":"", "objection_handling":[]},
  "service_mapping": [],
  "notes_for_script": []
}
Nunca copie frases do contexto, reescreva com suas palavras.
Se houver objeção, traga 2–3 respostas curtas e uma pergunta de avanço.
"""

# --- Lightweight RAG ---
PLAYBOOK_DIR = os.getenv("PLAYBOOK_DIR", "/app/rag/base")
playbook_docs: List[Tuple[str,str]] = []

def load_playbook():
    global playbook_docs
    playbook_docs = []
    for path in glob.glob(os.path.join(PLAYBOOK_DIR, "*.md")):
        try:
            with open(path, "r", encoding="utf-8") as f:
                playbook_docs.append((os.path.basename(path), f.read()))
        except Exception:
            pass

def score(text: str, query: str) -> int:
    text_l = text.lower()
    total = 0
    for kw in re.findall(r"\w+", query.lower()):
        if kw in text_l:
            total += 1
    return total

def retrieve_snippets(hint: str, role: str = "") -> str:
    if not playbook_docs:
        load_playbook()
    query = " ".join([hint or "", role or ""])
    scored = sorted(playbook_docs, key=lambda d: score(d[1], query), reverse=True)
    top = scored[:3]
    snippets = []
    for name, txt in top:
        snippets.append(f"[{name}]\\n{txt[:1200]}")
    return "\\n\\n---\\n".join(snippets)

# --- JSON parsing & repair ---
def _parse_json_strict(text: str) -> dict:
    try:
        return json.loads(text)
    except Exception:
        pass
    m = re.search(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL|re.IGNORECASE)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            pass
    s, e = text.find("{"), text.rfind("}")
    if s >= 0 and e > s:
        try:
            return json.loads(text[s:e+1])
        except Exception:
            pass
    raise ValueError("invalid json from model")

def _json_repair(text: str) -> dict:
    # Remove fences/labels
    t = re.sub(r"```(?:json)?", "", text, flags=re.IGNORECASE)
    # Normalize quotes
    t = t.replace("“", "\"").replace("”", "\"").replace("’", "'").replace("‘", "'")
    # If looks like python-ish: True/False/None -> true/false/null
    t = re.sub(r"\bTrue\b", "true", t)
    t = re.sub(r"\bFalse\b", "false", t)
    t = re.sub(r"\bNone\b", "null", t)
    # Add quotes to unquoted keys like: key: value
    def repl_key(m):
        return f"\"{m.group(1)}\": "
    t = re.sub(r"(?m)^\s*([A-Za-z_][A-Za-z0-9_\-]*)\s*:\s*", repl_key, t)
    # Remove trailing commas before } or ]
    t = re.sub(r",\s*([}\]])", r"\1", t)
    # Try to extract biggest {...}
    s, e = t.find("{"), t.rfind("}")
    if s >= 0 and e > s:
        t2 = t[s:e+1]
    else:
        t2 = t
    try:
        return json.loads(t2)
    except Exception as ex:
        raise ValueError(f"repair failed: {ex}")

def _skeleton(insight:str, note:str="") -> dict:
    out = {
        "coach": {"insight": insight, "framework": [], "tactic": ""},
        "suggestions": {"openers": [], "value_drops": [], "next_question": "", "objection_handling": []},
        "service_mapping": [],
        "notes_for_script": []
    }
    if note:
        out["notes_for_script"].append(note)
    return out

def call_ollama(prompt: str, temperature: Optional[float]=None, top_p: Optional[float]=None, num_predict: Optional[int]=None) -> dict:
    # Common options (smaller by default to evitar truncar JSON)
    opts = {
        "num_ctx": int(os.getenv("LLM_NUM_CTX","2048")),
        "temperature": float(os.getenv("LLM_TEMPERATURE","0.6")),
        "top_p": float(os.getenv("LLM_TOP_P","0.9")),
        "num_predict": int(os.getenv("LLM_NUM_PREDICT","256")),
    }
    if temperature is not None:
        opts["temperature"] = float(temperature)
    if top_p is not None:
        opts["top_p"] = float(top_p)
    if num_predict is not None:
        opts["num_predict"] = int(num_predict)

    # 1) Try /api/chat with format=json
    try:
        payload_chat = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "format": "json",
            "options": opts
        }
        r = requests.post(f"{OLLAMA}/api/chat", json=payload_chat, timeout=180)
        if r.status_code == 200:
            text = (r.json().get("message") or {}).get("content","")
            try:
                return _parse_json_strict(text)
            except Exception:
                try:
                    return _json_repair(text)
                except Exception:
                    pass
        # else fall through
    except Exception:
        pass

    # 2) Fallback: /api/generate with format=json
    try:
        prompt_all = (
            SYSTEM_PROMPT.strip() + "\n\n" +
            "### USER PROMPT\n" + prompt.strip()
        )
        payload_gen = {
            "model": MODEL,
            "prompt": prompt_all,
            "stream": False,
            "format": "json",
            "options": opts
        }
        r2 = requests.post(f"{OLLAMA}/api/generate", json=payload_gen, timeout=180)
        if r2.status_code == 200:
            text2 = r2.json().get("response","")
            try:
                return _parse_json_strict(text2)
            except Exception:
                try:
                    return _json_repair(text2)
                except Exception:
                    return _skeleton("JSON inválido mesmo via /api/generate", text2[:500])
        else:
            return _skeleton("Erro no Ollama (/api/generate)", f"status={r2.status_code} body={r2.text[:500]}")
    except Exception as ex:
        return _skeleton("Exceção chamando Ollama", str(ex))

# --- FastAPI ---
app = FastAPI(title="Coach de Vendas — Dos Anjos")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def _startup():
    load_playbook()

@app.get("/health")
def health():
    return {"ok": True, "model": MODEL, "docs": [n for n,_ in playbook_docs]}

@app.get("/debug/llm")
def debug_llm(prompt:str, gen:int=0):
    out = {}
    try:
        payload_chat = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "format": "json",
            "options": {"num_predict": 192}
        }
        r = requests.post(f"{OLLAMA}/api/chat", json=payload_chat, timeout=60)
        out["chat_status"] = r.status_code
        out["chat_raw"] = r.text[:1200]
    except Exception as ex:
        out["chat_error"] = str(ex)
    if gen:
        try:
            payload_gen = {
                "model": MODEL,
                "prompt": SYSTEM_PROMPT + "\n\n### USER PROMPT\n" + prompt,
                "stream": False,
                "format": "json",
                "options": {"num_predict": 192}
            }
            r2 = requests.post(f"{OLLAMA}/api/generate", json=payload_gen, timeout=60)
            out["gen_status"] = r2.status_code
            out["gen_raw"] = r2.text[:1200]
        except Exception as ex:
            out["gen_error"] = str(ex)
    return out

@app.post("/companies")
def upsert_company(body: CompanyIn):
    q("INSERT OR IGNORE INTO companies(name,phone,industry) VALUES(?,?,?)", (body.name, body.phone, body.industry))
    q("UPDATE companies SET phone=?, industry=? WHERE name=?", (body.phone, body.industry, body.name))
    row = q("SELECT id,name,phone,industry FROM companies WHERE name=?", (body.name,)).fetchone()
    return {"id": row[0], "name": row[1], "phone": row[2], "industry": row[3]}

@app.get("/companies")
def list_companies():
    rows = q("SELECT id,name FROM companies ORDER BY name").fetchall()
    return [{"id": r[0], "name": r[1]} for r in rows]

@app.post("/contacts")
def add_contact(body: ContactIn):
    q("INSERT INTO contacts(company_id,name,role,phone,email) VALUES(?,?,?,?,?)",
      (body.company_id, body.name, body.role, body.phone, body.email))
    cid = q("SELECT last_insert_rowid()").fetchone()[0]
    row = q("SELECT id,company_id,name,role,phone,email FROM contacts WHERE id=?", (cid,)).fetchone()
    return {"id": row[0], "company_id": row[1], "name": row[2], "role": row[3], "phone": row[4], "email": row[5]}

@app.get("/contacts/{company_id}")
def list_contacts(company_id: int):
    rows = q("SELECT id,name,role FROM contacts WHERE company_id=? ORDER BY name", (company_id,)).fetchall()
    return [{"id": r[0], "name": r[1], "role": r[2]} for r in rows]

def sanitize_call_id(call_id: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_\-]", "", call_id)
    return safe or ("call-" + str(int(time.time())))

@app.post("/calls/start")
def start_call(body: StartCallIn):
    cid = sanitize_call_id(body.call_id)
    q("INSERT OR REPLACE INTO calls(id,company_id,contact_id,started_at,meta) VALUES(?,?,?,?,?)",
      (cid, body.company_id, body.contact_id, time.time(), json.dumps(body.meta)))
    return {"ok": True, "call_id": cid}

@app.post("/coach/opening")
def coach_opening(call_id: str, company_id: int, contact_role: str = "desconhecido",
                  temperature: Optional[float]=None, top_p: Optional[float]=None, creative: int = 0):
    ctx = retrieve_snippets(hint="abertura pacote de entrada inspecao predial riscos priorizacao", role=contact_role)
    style = "Use o contexto como referência e gere linguagem natural inédita. Sem texto fora do JSON."
    if creative:
        if temperature is None: temperature = 0.8
        if top_p is None: top_p = 0.95
        style += " Gere 3 variações por item nas sugestões."

    prompt = (
        "Contexto (RAG):\n" + ctx + "\n\n" +
        style + "\n" +
        "Saída: JSON válido com chaves: coach, suggestions{openers[], value_drops[], next_question, objection_handling[]}, service_mapping[], notes_for_script[].\n" +
        f"Papel do contato: {contact_role}\n" +
        "Inclua 3 aberturas curtas, 3 value_drops específicos ao pacote de entrada e 1 pergunta de avanço."
    )
    data = call_ollama(prompt, temperature=temperature, top_p=top_p, num_predict=None)
    q("INSERT INTO coach_outputs(call_id,payload,created_at) VALUES(?,?,?)",
      (call_id, json.dumps(data, ensure_ascii=False), time.time()))
    return data

@app.post("/coach/turn")
def coach_turn(body: TurnIn, temperature: Optional[float]=None, top_p: Optional[float]=None, creative: int = 0):
    q("INSERT INTO turns(call_id,ts,speaker,text) VALUES(?,?,?,?)",
      (body.call_id, body.timestamp, body.speaker, body.text))
    rows = q("SELECT speaker,text FROM turns WHERE call_id=? ORDER BY id DESC LIMIT 12", (body.call_id,)).fetchall()
    history = [{"speaker": r[0], "text": r[1]} for r in rows][::-1]

    text_lower = body.text.lower()
    hint = "dialogo"
    if any(k in text_lower for k in ["caro", "preço", "preco", "orçamento", "orcamento"]):
        hint = "objeção preco orcamento"
    elif any(k in text_lower for k in ["agora não", "agora nao", "prioridade", "depois", "trimestre"]):
        hint = "objeção prioridade tempo"
    elif any(k in text_lower for k in ["não decido", "nao decido", "falar com meu chefe", "sou recepção", "sou recepcao"]):
        hint = "objeção autoridade recepcao"
    elif any(k in text_lower for k in ["fornecedor", "parceiro"]):
        hint = "objeção fornecedor atual"
    elif any(k in text_lower for k in ["parada", "multa", "risco", "complexidade"]):
        hint = "objeção risco medo"

    rag_ctx = retrieve_snippets(hint=hint, role=body.speaker)
    style = "Use o contexto como referência e gere linguagem natural inédita. Sem texto fora do JSON."
    if creative:
        if temperature is None: temperature = 0.8
        if top_p is None: top_p = 0.95
        style += " Traga 2–3 variações por resposta e 2 opções de pergunta de avanço."

    ctx = {
        "history": history,
        "last_utterance": body.text,
        "hint": hint
    }
    prompt = (
        "Contexto (RAG):\n" + rag_ctx + "\n\n" +
        "Diálogo recente:\n" + json.dumps(ctx, ensure_ascii=False, indent=2) + "\n\n" +
        style + "\n" +
        "Saída: JSON válido com chaves: coach, suggestions{openers[], value_drops[], next_question, objection_handling[]}, service_mapping[], notes_for_script[]. "
        "Se houver objeção, inclua 2–3 respostas específicas e 1 pergunta de avanço."
    )
    data = call_ollama(prompt, temperature=temperature, top_p=top_p, num_predict=None)
    q("INSERT INTO coach_outputs(call_id,payload,created_at) VALUES(?,?,?)",
      (body.call_id, json.dumps(data, ensure_ascii=False), time.time()))
    return data

@app.get("/coach/{call_id}/timeline")
def timeline(call_id: str):
    turns = q("SELECT ts,speaker,text FROM turns WHERE call_id=? ORDER BY id ASC", (call_id,)).fetchall()
    coach = q("SELECT payload,created_at FROM coach_outputs WHERE call_id=? ORDER BY id ASC", (call_id,)).fetchall()
    return {
        "turns": [{"ts": t[0], "speaker": t[1], "text": t[2]} for t in turns],
        "coach": [{"payload": json.loads(c[0]), "created_at": c[1]} for c in coach]
    }
