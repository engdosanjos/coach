from fastapi import APIRouter
from services.persistence import DB

router = APIRouter()
db = DB()

@router.get("/{call_id}")
def get_contacts(call_id: str):
    return db.get_contacts(call_id)
