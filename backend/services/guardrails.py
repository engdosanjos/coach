def filter_output(payload: dict) -> dict:
    # Regras simples: cortar respostas muito longas e garantir campos obrigatórios.
    if not payload.get("coach"):
        payload["coach"] = {"insight":"", "framework":[], "tactic":""}
    for key in ["openers","value_drops","objection_handling"]:
        if key in payload.get("suggestions", {}):
            payload["suggestions"][key] = payload["suggestions"][key][:3]
    return payload
