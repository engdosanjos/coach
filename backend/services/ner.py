import re, spacy
try:
    nlp = spacy.load("pt_core_news_lg")
except Exception:
    nlp = spacy.blank("pt")

RE_PHONE = re.compile(r"(?:\+?55\s?)?0?\d{2}\s?9?\d{4}-?\d{4}")
RE_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
RE_CNPJ  = re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b")

def extract_entities(text: str):
    ents = []
    if hasattr(nlp, "pipe"):
        doc = nlp(text)
        for e in getattr(doc, "ents", []):
            if e.label_ in ["PER", "PERSON"]:
                ents.append({"type":"PERSON","value":e.text})
            if e.label_ in ["ORG"]:
                ents.append({"type":"ORG","value":e.text})
    for m in RE_PHONE.findall(text):
        v = m if isinstance(m, str) else "".join(m)
        ents.append({"type":"PHONE","value":v})
    for m in RE_EMAIL.findall(text):
        ents.append({"type":"EMAIL","value":m})
    for m in RE_CNPJ.findall(text):
        ents.append({"type":"CNPJ","value":m})
    return ents
