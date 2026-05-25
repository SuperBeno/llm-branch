from fastapi import APIRouter

from services.llm_router import list_available_models

router = APIRouter(prefix="/models", tags=["models"])


@router.get("")
async def get_models():
    models = await list_available_models()
    return {"models": models}
