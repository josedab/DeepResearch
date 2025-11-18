"""
Pytest configuration for cache tests.
"""

import sys
import os

# Add inference directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
