#!/usr/bin/env python
"""
Energy Dashboard - Quick Start
Runs the Flask application with proper configuration
"""

import os
import sys
from pathlib import Path

def main():
    """Start the Flask application"""

    print("=" * 60)
    print("Energy Analytics Dashboard - Starting Server")
    print("=" * 60)
    print()

    # Check if we're in the project directory
    if not Path('app.py').exists():
        print("Error: app.py not found. Make sure you're in the project directory.")
        sys.exit(1)

    # Import Flask app
    try:
        from app import app
        print("✓ Flask app loaded successfully")
    except Exception as e:
        print(f"✗ Error loading app: {e}")
        sys.exit(1)

    print()
    print("=" * 60)
    print("Server Starting...")
    print("=" * 60)
    print()
    print("📱 Dashboard: http://localhost:5000")
    print("📊 Analytics: http://localhost:5000/analytics")
    print("⚡ Predict: http://localhost:5000/predict")
    print()
    print("Press Ctrl+C to stop the server")
    print()
    print("=" * 60)
    print()

    try:
        # Run the app
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=True,
            use_reloader=True,
            use_debugger=True
        )
    except KeyboardInterrupt:
        print("\n\nServer stopped.")
        sys.exit(0)
    except Exception as e:
        print(f"\nError: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
