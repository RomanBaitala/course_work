"""
Скрипт швидкого запуску веб-сервера Uvicorn для Hotel Management System.
Запуск: python backend/run_server.py
"""

import os
import sys

# Додаємо корінь backend для імпорту app
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import uvicorn

if __name__ == "__main__":
    print("=" * 60)
    print("Запуск сервера готелю «Брама»...")
    print("Сайт для гостей:   http://127.0.0.1:8000/app/")
    print("Адмінка:           http://127.0.0.1:8000/app/admin/")
    print("Swagger (API):     http://127.0.0.1:8000/docs")
    print("=" * 60)
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)
