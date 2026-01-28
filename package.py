"""PyInstaller Bundling Script for SenseiSpeech.

This script creates a standalone Windows executable bundle of SenseiSpeech.
The resulting .exe can be distributed and run on any Windows 10/11 machine
without requiring Python installation.

Usage:
    python package.py [--onedir]

    --onedir: Create a folder bundle instead of a single .exe file
              (faster to build, easier to debug, but more files)

Output:
    dist/SenseiSpeech.exe (or dist/SenseiSpeech/ if --onedir)

Requirements:
    pip install pyinstaller

Notes:
    - The bundled app includes all dependencies (PyQt6, Whisper, etc.)
    - Whisper models are NOT bundled - they download on first run
    - The assets/ folder is included for icons
    - user_data/ directory is created at runtime for logs and settings
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path


def get_pyinstaller_args(onedir: bool = False) -> list[str]:
    """Build PyInstaller command arguments.

    Args:
        onedir: If True, create folder bundle. If False, create single .exe.

    Returns:
        List of command-line arguments for PyInstaller.
    """
    # Base directory
    base_dir = Path(__file__).parent.absolute()
    assets_dir = base_dir / "assets"
    senseispeech_dir = base_dir / "senseispeech"

    # Entry point
    entry_script = base_dir / "main.py"

    args = [
        "pyinstaller",
        "--name=SenseiSpeech",
        "--windowed",  # No console window (GUI app)
        "--noconfirm",  # Overwrite existing build
        "--clean",  # Clean PyInstaller cache
    ]

    # Bundle mode
    if onedir:
        args.append("--onedir")
    else:
        args.append("--onefile")

    # Icon (use SVG through conversion or fallback)
    icon_path = assets_dir / "icon.svg"
    ico_path = base_dir / "icon.ico"

    # If we have a .ico file, use it
    if ico_path.exists():
        args.append(f"--icon={ico_path}")
    elif icon_path.exists():
        # SVG needs conversion - PyInstaller doesn't support SVG directly
        # We'll skip icon for now if no .ico exists
        print("Note: No .ico file found. Bundle will use default icon.")
        print("      To add custom icon, convert assets/icon.svg to icon.ico")

    # Add data files
    # PyInstaller syntax: --add-data "source;destination" (Windows) or "source:destination" (Unix)
    sep = ";" if sys.platform == "win32" else ":"

    # Include assets folder
    if assets_dir.exists():
        args.append(f"--add-data={assets_dir}{sep}assets")

    # Hidden imports - modules that PyInstaller might miss
    hidden_imports = [
        # PyQt6 plugins
        "PyQt6.QtCore",
        "PyQt6.QtGui",
        "PyQt6.QtWidgets",
        "PyQt6.sip",
        # Audio
        "sounddevice",
        "scipy.signal",
        "numpy",
        # Whisper
        "pywhispercpp",
        "pywhispercpp.model",
        # Keyboard/clipboard
        "keyboard",
        "pyperclip",
        "pyautogui",
        # Windows-specific
        "ctypes",
        "ctypes.wintypes",
        "winreg",
    ]

    for imp in hidden_imports:
        args.append(f"--hidden-import={imp}")

    # Collect all submodules for certain packages
    collect_all = [
        "sounddevice",
        "PyQt6",
        "pywhispercpp",
    ]

    for pkg in collect_all:
        args.append(f"--collect-all={pkg}")

    # Exclude unnecessary modules to reduce bundle size
    excludes = [
        "tkinter",
        "matplotlib",
        "PIL",
        "IPython",
        "jupyter",
        "notebook",
        "pytest",
        "setuptools",
        "pip",
    ]

    for exc in excludes:
        args.append(f"--exclude-module={exc}")

    # Add the entry script
    args.append(str(entry_script))

    return args


def clean_build_dirs():
    """Remove previous build artifacts."""
    dirs_to_clean = ["build", "dist", "__pycache__"]

    for dir_name in dirs_to_clean:
        dir_path = Path(dir_name)
        if dir_path.exists():
            print(f"Cleaning {dir_name}/...")
            shutil.rmtree(dir_path, ignore_errors=True)

    # Remove .spec file
    spec_file = Path("SenseiSpeech.spec")
    if spec_file.exists():
        spec_file.unlink()


def build(onedir: bool = False, clean: bool = True):
    """Run PyInstaller to create the bundle.

    Args:
        onedir: If True, create folder bundle instead of single .exe.
        clean: If True, clean previous build artifacts first.
    """
    print("=" * 60)
    print("SenseiSpeech - PyInstaller Bundle Builder")
    print("=" * 60)
    print()

    # Check PyInstaller is installed
    try:
        import PyInstaller
        print(f"PyInstaller version: {PyInstaller.__version__}")
    except ImportError:
        print("ERROR: PyInstaller not installed!")
        print("Run: pip install pyinstaller")
        sys.exit(1)

    # Clean if requested
    if clean:
        print("\n[1/3] Cleaning previous builds...")
        clean_build_dirs()

    # Get arguments
    print("\n[2/3] Preparing build configuration...")
    args = get_pyinstaller_args(onedir=onedir)

    print("\nPyInstaller command:")
    print(" ".join(args[:5]) + " ...")
    print()

    # Run PyInstaller
    print("[3/3] Running PyInstaller (this may take several minutes)...")
    print("-" * 60)

    result = subprocess.run(args, cwd=Path(__file__).parent)

    print("-" * 60)

    if result.returncode == 0:
        print("\n" + "=" * 60)
        print("BUILD SUCCESSFUL!")
        print("=" * 60)

        if onedir:
            output_path = Path("dist") / "SenseiSpeech"
            print(f"\nOutput folder: {output_path.absolute()}")
            print(f"Run: {output_path / 'SenseiSpeech.exe'}")
        else:
            output_path = Path("dist") / "SenseiSpeech.exe"
            print(f"\nOutput file: {output_path.absolute()}")

            if output_path.exists():
                size_mb = output_path.stat().st_size / (1024 * 1024)
                print(f"Size: {size_mb:.1f} MB")

        print("\nNotes:")
        print("- Whisper models will download on first run (~150MB for base.en)")
        print("- Models are stored in: ~/.senseispeech/models/")
        print("- User data is stored in: ./user_data/")
        print()

        return True
    else:
        print("\n" + "=" * 60)
        print("BUILD FAILED!")
        print("=" * 60)
        print("\nCheck the output above for errors.")
        print("Common issues:")
        print("- Missing dependencies: pip install pyinstaller")
        print("- Import errors: check hidden_imports in this script")
        print()
        return False


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Bundle SenseiSpeech into a standalone Windows executable."
    )
    parser.add_argument(
        "--onedir",
        action="store_true",
        help="Create folder bundle instead of single .exe (faster build, easier debug)"
    )
    parser.add_argument(
        "--no-clean",
        action="store_true",
        help="Don't clean previous build artifacts"
    )

    args = parser.parse_args()

    success = build(onedir=args.onedir, clean=not args.no_clean)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
