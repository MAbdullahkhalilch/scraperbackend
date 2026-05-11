#!/bin/bash
echo "Installing dependencies..."
pip3 install -r requirements.txt
playwright install chromium
echo "Starting backend on http://localhost:8000"
uvicorn main:app --reload --port 8000
