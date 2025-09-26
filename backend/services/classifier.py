KEYS = {
  "preco": ["caro","preço","orçamento","budget"],
  "tempo": ["agora não","depois","próximo trimestre","sem tempo","mais pra frente"],
  "autoridade": ["não decido","meu chefe","gestor","diretoria","responsável decide"],
  "fornecedor": ["já temos","fornecedor atual","contrato vigente"],
  "risco": ["parar a produção","multa","fiscalização","complexidade"]
}

def rule_labels(text: str):
  t = (text or "").lower()
  lab = {"objection": None, "intent":"desconhecida", "pain_points":[]}
  for k, kws in KEYS.items():
    if any(kw in t for kw in kws):
      lab["objection"] = k
  if "sou da recepção" in t or "atendimento" in t:
    role = "recepcao"
  elif "sou gerente" in t or "sou responsável" in t or "sou diretor" in t:
    role = "decisor"
  else:
    role = "desconhecido"
  return role, lab
