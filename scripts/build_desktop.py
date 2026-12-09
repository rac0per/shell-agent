"""Build a relocatable desktop bundle on the target operating system."""
import argparse
from pathlib import Path
from shutil import make_archive
import subprocess
import sys


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sign-windows", nargs=2, metavar=("THUMBPRINT", "TIMESTAMP_URL"),
                        help="Sign the Windows release with a trusted publisher certificate before archiving.")
    args = parser.parse_args()
    if args.sign_windows and sys.platform != "win32":
        parser.error("--sign-windows requires Windows")
    root = Path(__file__).resolve().parents[1]
    command = [
        sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm", "--onedir", "--name", "ShellAgent",
        "--specpath", str(root / "build"), "--paths", str(root / "src"), "--collect-data", "shell_agent",
        "--exclude-module", "sentence_transformers", "--exclude-module", "torch",
        str(root / "scripts" / "launch_desktop.py"),
    ]
    if sys.platform == "win32":
        command[-1:-1] = ["--windowed", "--icon", str(root / "src/shell_agent/assets/shell-agent.ico")]
    subprocess.run(command, cwd=root, check=True)
    target = root / "dist"
    platform = "windows" if sys.platform == "win32" else "linux"
    if args.sign_windows:
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-File",
                        str(root / "scripts" / "sign_desktop.ps1"), str(target / "ShellAgent"),
                        *args.sign_windows], check=True)
        platform = "windows-signed"
    archive = make_archive(str(target / f"ShellAgent-{platform}"),
                           "zip" if sys.platform == "win32" else "gztar", target, "ShellAgent")
    print(archive)
