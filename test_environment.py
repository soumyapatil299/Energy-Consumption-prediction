#!/usr/bin/env python
"""
Energy Dashboard Test Runner
Tests the Flask application and verifies all features work correctly
"""

import sys
import os
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_environment():
    """Check if the environment is properly set up"""
    logger.info("Checking environment...")

    # Check Python version
    if sys.version_info < (3, 8):
        logger.error("Python 3.8+ required")
        return False
    logger.info(f"✓ Python {sys.version_info.major}.{sys.version_info.minor}")

    # Check virtual environment
    if not hasattr(sys, 'real_prefix') and not (
        hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
    ):
        logger.warning("⚠ Not running in virtual environment")
    else:
        logger.info("✓ Virtual environment active")

    return True

def check_dependencies():
    """Check if all required dependencies are installed"""
    logger.info("\nChecking dependencies...")

    required = {
        'flask': 'Flask',
        'flask_sqlalchemy': 'Flask-SQLAlchemy',
        'jinja2': 'Jinja2',
        'werkzeug': 'Werkzeug',
    }

    missing = []
    for module, name in required.items():
        try:
            __import__(module)
            logger.info(f"✓ {name}")
        except ImportError:
            logger.warning(f"✗ {name} (missing)")
            missing.append(name)

    if missing:
        logger.error(f"\nMissing packages: {', '.join(missing)}")
        logger.info("Install with: pip install -r requirements_enhanced.txt")
        return False

    return True

def check_templates():
    """Check if template files exist and are valid"""
    logger.info("\nChecking template files...")

    templates_dir = Path('templates')
    if not templates_dir.exists():
        logger.error(f"✗ Templates directory not found: {templates_dir}")
        return False

    required_templates = [
        'dashboard_enhanced.html',
        'base_enhanced.html',
    ]

    for template in required_templates:
        template_path = templates_dir / template
        if template_path.exists():
            logger.info(f"✓ {template}")

            # Check for required script tags
            with open(template_path, 'r') as f:
                content = f.read()
                if 'html2canvas' in content and 'jspdf' in content:
                    logger.info(f"  - PDF export libraries found")
                if 'energyTrendChart' in content:
                    logger.info(f"  - Chart functionality found")
        else:
            logger.warning(f"✗ {template} (not found)")

    return True

def check_static_files():
    """Check if static files exist"""
    logger.info("\nChecking static files...")

    static_dir = Path('static')
    if not static_dir.exists():
        logger.error(f"✗ Static directory not found: {static_dir}")
        return False

    required_files = [
        'style_enhanced.css',
        'script_enhanced.js',
    ]

    for filename in required_files:
        filepath = static_dir / filename
        if filepath.exists():
            size = filepath.stat().st_size
            logger.info(f"✓ {filename} ({size} bytes)")
        else:
            logger.warning(f"✗ {filename} (not found)")

    return True

def check_flask_app():
    """Check if Flask app can be imported"""
    logger.info("\nChecking Flask application...")

    try:
        # Try to import app
        from app import app
        logger.info("✓ Flask app imports successfully")

        # Check routes
        routes = []
        for rule in app.url_map.iter_rules():
            if rule.endpoint != 'static':
                routes.append(rule.rule)

        if routes:
            logger.info(f"✓ Found {len(routes)} routes")
            logger.info(f"  Sample routes: {', '.join(routes[:3])}")

        return True
    except Exception as e:
        logger.error(f"✗ Error importing Flask app: {e}")
        logger.info("\nNote: Database connection may be required")
        logger.info("Make sure MySQL is running with proper credentials")
        return False

def test_html_file():
    """Check if the standalone HTML test file is available"""
    logger.info("\nChecking test HTML file...")

    test_file = Path('dashboard_test.html')
    if test_file.exists():
        logger.info(f"✓ {test_file} exists (standalone demo)")
        logger.info("  This file can be opened directly in a browser for testing")
        return True
    else:
        logger.warning(f"✗ {test_file} not found")
        return False

def run_all_checks():
    """Run all environment checks"""
    logger.info("=" * 60)
    logger.info("Energy Dashboard - Environment Check")
    logger.info("=" * 60)

    checks = [
        ("Environment", check_environment),
        ("Dependencies", check_dependencies),
        ("Templates", check_templates),
        ("Static Files", check_static_files),
        ("Flask App", check_flask_app),
        ("Test File", test_html_file),
    ]

    results = {}
    for name, check_func in checks:
        try:
            results[name] = check_func()
        except Exception as e:
            logger.error(f"Error in {name} check: {e}")
            results[name] = False

    logger.info("\n" + "=" * 60)
    logger.info("Check Summary")
    logger.info("=" * 60)

    for name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        logger.info(f"{status}: {name}")

    all_passed = all(results.values())

    logger.info("\n" + "=" * 60)
    if all_passed:
        logger.info("✓ All checks passed!")
        logger.info("\nTo start the Flask server, run:")
        logger.info("  python app.py")
        logger.info("\nOr test the dashboard directly:")
        logger.info("  Open dashboard_test.html in your browser")
    else:
        logger.warning("⚠ Some checks failed")
        logger.info("\nTo fix issues:")
        logger.info("1. Ensure MySQL is running")
        logger.info("2. Install dependencies: pip install -r requirements_enhanced.txt")
        logger.info("3. Set up database: mysql < database_enhanced.sql")
    logger.info("=" * 60)

    return 0 if all_passed else 1

if __name__ == '__main__':
    sys.exit(run_all_checks())
