import sys
import os

# Add project root to sys.path so "from src.X" works when running as "python src/main.py"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.cli import app

if __name__ == "__main__":
    app()
