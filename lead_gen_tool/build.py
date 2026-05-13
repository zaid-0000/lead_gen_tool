"""
Build Script — Creates standalone executable using PyInstaller
Run: python build.py
"""

import subprocess
import sys
import os
from pathlib import Path

APP_NAME = "LeadHunterPro"
ENTRY_POINT = "main.py"
ICON_PATH = "assets/icon.ico"  # Windows icon (optional)

def build():
    print("=" * 50)
    print("  ⚡ Building LeadHunter Pro Executable")
    print("=" * 50)

    # Install PyInstaller if not present
    try:
        import PyInstaller
    except ImportError:
        print("Installing PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)

    # Build command
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",               # Single file output
        "--windowed",              # No console window
        f"--name={APP_NAME}",
        "--clean",                 # Clean build cache
        "--noconfirm",             # Overwrite without asking

        # Include data folders
        "--add-data=gui:gui",
        "--add-data=scraper:scraper",
        "--add-data=extractors:extractors",
        "--add-data=exports:exports",
        "--add-data=utils:utils",

        # Hidden imports (dynamically loaded modules)
        "--hidden-import=customtkinter",
        "--hidden-import=playwright",
        "--hidden-import=bs4",
        "--hidden-import=pandas",
        "--hidden-import=openpyxl",
        "--hidden-import=lxml",
    ]

    # Add icon if it exists
    if Path(ICON_PATH).exists():
        cmd.append(f"--icon={ICON_PATH}")

    cmd.append(ENTRY_POINT)

    print(f"\nRunning: {' '.join(cmd)}\n")
    result = subprocess.run(cmd, cwd=str(Path(__file__).parent))

    if result.returncode == 0:
        print("\n" + "=" * 50)
        print("  ✅ Build SUCCESSFUL!")
        print(f"  Output: dist/{APP_NAME}")
        print("=" * 50)
    else:
        print("\n❌ Build FAILED. Check output above.")
        sys.exit(1)

if __name__ == "__main__":
    build()
