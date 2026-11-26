from fastapi import APIRouter

from app.auth import login
from app.schemas import LoginRequest

router = APIRouter()


@router.post("/login", tags=["authentication"])
def create_session(request: LoginRequest) -> dict:
    return login(request)
