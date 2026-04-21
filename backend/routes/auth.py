from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from config import DEMO_PASSWORD, DEMO_USERNAME

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(payload: LoginRequest):
    if payload.username == DEMO_USERNAME and payload.password == DEMO_PASSWORD:
        return {"status": "success"}
    raise HTTPException(status_code=401, detail="Invalid credentials")
