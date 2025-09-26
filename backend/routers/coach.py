from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Literal, List, Optional
from utils.schemas import Turn, CoachOutput
from services import ner, classifier, rag, llm, guardrails
from services.persistence import DB

router = APIRouter()
db = DB()

class CoachTurn(Turn):
    pass

@router.post("/turn", response_model=CoachOutput)
def handle_turn(payload: CoachTurn):
    # Persist turn
    db.insert_turn(payload.call_id, payload.timestamp, payload.speaker, payload.text)

    # NER
    ents = ner.extract_entities(payload.text)
    for e in ents:
        db.insert_contact(payload.call_id, None, e["type"], e["value"])

    # Classify
    role, labels = classifier.rule_labels(payload.text)
    labels_payload = {
        "contact_role": role,
        "intent": labels.get("intent","desconhecida"),
        "pain_points": labels.get("pain_points",[]),
        "objection": labels.get("objection"),
        "funnel_stage": "abertura"
    }
    db.insert_insight(payload.call_id, None, labels_payload["intent"],
                      labels_payload["pain_points"], labels_payload["objection"],
                      labels_payload["funnel_stage"], 0.80)

    # Fetch short history
    history = db.get_last_turns(payload.call_id, limit=5)

    # RAG
    snippets = rag.search(payload.text, topk=3)

    # Services map
    services = rag.load_services_map()

    # LLM Coach
    coach_json = llm.generate_coach_output(
        call_id=payload.call_id,
        history=history,
        snippets=snippets,
        services=services,
        last_utt=payload.text
    )

    # Guardrails
    coach_json = guardrails.filter_output(coach_json)

    # Persist
    db.insert_coach_output(payload.call_id, coach_json)

    return coach_json

@router.get("/{call_id}/timeline")
def timeline(call_id: str):
    return {
        "turns": db.get_turns(call_id),
        "insights": db.get_insights(call_id),
        "coach": db.get_coach_outputs(call_id)
    }
