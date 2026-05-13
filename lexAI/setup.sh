#!/bin/bash
set -e
echo ""
echo "╔═══════════════════════════════════════════════╗"
echo "║      LexAI — Legal Document AI System         ║"
echo "║      Pearson Specter Litt                      ║"
echo "╚═══════════════════════════════════════════════╝"
echo ""

# Check Python
python3 --version >/dev/null 2>&1 || { echo "ERROR: Python 3.9+ required"; exit 1; }
node --version >/dev/null 2>&1 || { echo "ERROR: Node.js 18+ required"; exit 1; }

# Check Tesseract
if ! command -v tesseract &>/dev/null; then
  echo "⚠ Tesseract not found. Install with:"
  echo "  Ubuntu/Debian: sudo apt-get install tesseract-ocr poppler-utils"
  echo "  macOS: brew install tesseract poppler"
  echo ""
fi

echo "→ Setting up backend..."
cd backend
[ ! -f .env ] && cp .env.example .env && echo "  Created .env — please set GROQ_API_KEY"
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt -q
mkdir -p uploads chroma_db
cd ..

echo ""
echo "→ Setting up frontend..."
cd frontend
npm install --silent
cd ..

echo ""
echo "╔═══════════════════════════════════════════════╗"
echo "║  Setup complete!                               ║"
echo "║                                               ║"
echo "║  1. Edit backend/.env → set GROQ_API_KEY ║"
echo "║  2. Start MySQL (or use docker-compose)       ║"
echo "║  3. Run: ./run.sh                             ║"
echo "╚═══════════════════════════════════════════════╝"
