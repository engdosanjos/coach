import os, glob, json, yaml

SERVICES_MAP = "/app/data/services_map.yaml"

def load_services_map():
    p = SERVICES_MAP
    if not os.path.exists(p):
        return []
    with open(p, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def search(query: str, topk: int = 3):
    # Placeholder: retorna caminhos dos md (não há embedding aqui para rodar 'out of the box')
    files = glob.glob("/app/data/playbook/*.md")
    # Em produção, substitua por Qdrant/FAISS com embeddings.
    snippets = []
    for fp in files[:topk]:
        with open(fp, "r", encoding="utf-8") as f:
            txt = f.read()
        snippets.append({"path": fp, "excerpt": txt[:400]})
    return snippets
