"""Installs both server and client.  Run: python install.py"""
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parent
main = runpy.run_path(str(ROOT / "atlas-client" / "install.py"))["main"]
folders = [ROOT / "atlas-server", ROOT / "atlas-client"]
main([f for f in folders if (f / "requirements.txt").exists()])  # server may be absent
