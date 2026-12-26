"""One-command installer: creates .venv and installs requirements.  Run: python install.py"""
import os
import subprocess
import sys
import venv
from pathlib import Path


def python_in(folder: Path) -> Path:
    return folder / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def install(folder: Path):
    print(f"\n==> {folder.name}")
    python = python_in(folder)
    broken = not python.exists() or subprocess.run([str(python), "-m", "pip", "--version"],
                                                   capture_output=True).returncode != 0
    if broken:  # missing, or left over after the folder was moved
        print("creating .venv ...")
        venv.create(folder / ".venv", with_pip=True, clear=True)
    print("installing requirements ...")
    subprocess.run([str(python), "-m", "pip", "install", "-r", str(folder / "requirements.txt")], check=True)


def main(folders: list[Path]):
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10 or newer is required")
    try:
        for folder in folders:
            install(folder)
    except (subprocess.CalledProcessError, OSError) as exc:
        sys.exit(f"\nInstallation FAILED: {exc}")
    print("\nInstallation complete.")
    for folder in folders:
        script = "server.py" if (folder / "server.py").exists() else "client.py"
        print(f"  cd {folder}\n  {python_in(folder).relative_to(folder)} {script}")


if __name__ == "__main__":
    main([Path(__file__).resolve().parent])
