"""Build a relocatable desktop bundle on the target operating system."""
from pathlib import Path
from shutil import make_archive
import subprocess
import sys


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--name", "ShellAgent",
        "--specpath", str(root / "build"), "--paths", str(root / "src"), "--collect-data", "shell_agent",
        "--exclude-module", "sentence_transformers", "--exclude-module", "torch",
        str(root / "scripts" / "launch_desktop.py"),
    ]
    if sys.platform == "win32":
        command.insert(-1, "--windowed")
    subprocess.run(command, cwd=root, check=True)
    target = root / "dist"
    platform = "windows" if sys.platform == "win32" else "linux"
    archive = make_archive(str(target / f"ShellAgent-{platform}"),
                           "zip" if sys.platform == "win32" else "gztar", target, "ShellAgent")
    print(archive)
