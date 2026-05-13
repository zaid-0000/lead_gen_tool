"""
LeadHunter Pro - Main Entry Point
Professional Lead Generation Tool for Google Maps
"""

import sys
import os
import logging
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Setup basic logging before GUI loads
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

def main():
    """Main application entry point."""
    try:
        # Check Python version
        if sys.version_info < (3, 8):
            print("ERROR: Python 3.8+ is required.")
            sys.exit(1)

        # Import and launch GUI
        from gui.app import LeadHunterApp
        app = LeadHunterApp()
        app.run()

    except ImportError as e:
        print(f"ERROR: Missing dependency: {e}")
        print("Please run: pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        logging.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
