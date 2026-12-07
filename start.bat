@echo off
call .venv\Scripts\activate
python -m uvicorn app:app --host 127.0.0.1 --port 8001
