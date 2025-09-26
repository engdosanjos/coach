from pydantic import BaseModel
from typing import Literal

class Turn(BaseModel):
    call_id: str
    timestamp: float
    speaker: Literal["cliente","vendedor"]
    text: str
    lang: str = "pt-BR"
