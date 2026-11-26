from fastapi import APIRouter
from .plugins_local import router as r_crud

router = APIRouter(tags=["Plugins"])
router.include_router(r_crud)
