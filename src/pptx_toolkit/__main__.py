"""Allow running the CLI as ``python -m pptx_toolkit``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
