"""Admin panel endpoints"""
from fastapi import APIRouter

router = APIRouter()

@router.get("/dashboard")
async def get_dashboard():
    return {"message": "Admin dashboard endpoint - to be implemented"}

@router.get("/settings")
async def get_settings():
    return {"message": "Admin settings endpoint - to be implemented"}
