"""
Головна точка входу FastAPI додатку "Система управління готелем".
Підключає REST API маршрути, CORS middleware, автоматичну документацію Swagger
та роздає веб-інтерфейс (frontend/public) за адресою /app/.
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.admin import router as admin_router
from app.api.v1.auth import router as auth_router
from app.api.v1.bookings import router as bookings_router
from app.api.v1.packages import router as packages_router
from app.api.v1.rooms import router as rooms_router
from app.api.v1.services import router as services_router
from app.api.v1.users import router as users_router
from app.database.connection import db_manager

# Ініціалізація додатку
app = FastAPI(
    title="Hotel Management System API",
    description="""
    REST API для курсової роботи «Система управління готелем» (Варіант №3).
    Включає управління номерним фондом, онлайн-бронювання, калькулятор вартості,
    персональний кабінет клієнта та аналітичні звіти для адміністрації.
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Дозволяємо CORS для легкого підключення будь-якого фронтенду
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Підключення роутерів API v1
api_prefix = "/api/v1"
app.include_router(auth_router, prefix=api_prefix)
app.include_router(rooms_router, prefix=api_prefix)
app.include_router(services_router, prefix=api_prefix)
app.include_router(packages_router, prefix=api_prefix)
app.include_router(bookings_router, prefix=api_prefix)
app.include_router(users_router, prefix=api_prefix)
app.include_router(admin_router, prefix=api_prefix)


class FrontendFiles(StaticFiles):
    """
    Статика без «застарілого» кешу: браузер щоразу перевіряє, чи змінився файл
    (сервер відповідає 304, якщо ні), тож після оновлення CSS/JS не треба чистити кеш.
    """

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"
        return response


# Веб-інтерфейс роздає той самий сервер, тож фронтенд і API на одному origin
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "public"))
if os.path.isdir(FRONTEND_DIR):
    app.mount("/app", FrontendFiles(directory=FRONTEND_DIR, html=True), name="frontend")


@app.get("/", include_in_schema=False)
def index():
    """Головна сторінка відкриває сайт готелю."""
    return RedirectResponse(url="/app/")


@app.get("/api", tags=["General"])
def root():
    """Кореневий ендпоінт перевірки працездатності сервера."""
    return JSONResponse(
        {
            "service": "Hotel Management System REST API",
            "status": "online",
            "version": "1.0.0",
            "docs_url": "/docs",
            "redoc_url": "/redoc",
            "web_app": "/app/",
            "endpoints": {
                "rooms": f"{api_prefix}/rooms",
                "services": f"{api_prefix}/services",
                "packages": f"{api_prefix}/packages",
                "bookings": f"{api_prefix}/bookings",
                "users": f"{api_prefix}/users",
                "admin_reports": f"{api_prefix}/admin/reports/financial",
            },
        }
    )
