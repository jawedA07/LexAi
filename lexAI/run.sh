#!/bin/bash
echo "Starting LexAI..."

# Backend
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000 &
BACK_PID=$!
cd ..

# Frontend
cd frontend
npm run dev &
FRONT_PID=$!
cd ..

echo ""
echo "✅ LexAI running!"
echo "   Frontend: http://localhost:5173"
echo "   Backend:  http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop"
trap "kill $BACK_PID $FRONT_PID 2>/dev/null" INT
wait
