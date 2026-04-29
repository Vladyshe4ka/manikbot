from handlers.admin import router as admin_router
from handlers.booking import router as booking_router
from handlers.common import router as common_router

__all__ = ["admin_router", "booking_router", "common_router"]
