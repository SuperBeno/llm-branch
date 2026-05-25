from fastapi import APIRouter

from models.settings import SettingsOut, SettingsUpdate
from services.app_settings import get_app_settings

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=SettingsOut)
async def get_settings():
    return get_app_settings().to_public()


@router.patch("", response_model=SettingsOut)
async def patch_settings(body: SettingsUpdate):
    patch = body.model_dump(exclude_unset=True)
    mgr = get_app_settings()
    mgr.update(patch)
    return mgr.to_public()
