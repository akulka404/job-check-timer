#!/usr/bin/env python3
"""Bootstrap launcher — adds venv site-packages to path, then runs timer.py.
Works without activating the venv (avoids pyvenv.cfg permission issues in .app bundles).
Called directly by the Homebrew python3.13 binary."""

import sys, os

# Project root = same directory as this script
PROJECT = os.path.dirname(os.path.abspath(__file__))

# Find venv site-packages
import glob
sp = glob.glob(os.path.join(PROJECT, "venv", "lib", "python*", "site-packages"))
if sp:
    sys.path.insert(0, sp[0])

# Run timer.py
exec(open(os.path.join(PROJECT, "timer.py")).read())
