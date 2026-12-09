import sys
from pathlib import Path

MAIN_APP_DIR = Path(__file__).resolve().parent / "Main App"
if str(MAIN_APP_DIR) not in sys.path:
    sys.path.insert(0, str(MAIN_APP_DIR))

from main import main

if __name__ == "__main__":
    main()
