from fastapi import APIRouter

router = APIRouter()

@router.get("/demo")
def demo():
    return {"msg": "stream placeholder (use POST /coach/turn para testes)"}