"""PyInstaller entry point for the pptx-toolkit desktop app.

The GUI itself lives in ``pptx_toolkit.gui`` (installed with the package);
this thin wrapper exists so PyInstaller has a top-level script to freeze:

    pip install . pyinstaller
    pyinstaller --onefile --windowed --name pptx-toolkit-desktop desktop_main.py

On macOS ``--windowed`` produces ``dist/pptx-toolkit-desktop.app``; on Windows
``dist/pptx-toolkit-desktop.exe``; on Linux ``dist/pptx-toolkit-desktop``.
"""

from pptx_toolkit.gui import main

if __name__ == "__main__":
    raise SystemExit(main())
