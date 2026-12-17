"""Desktop GUI for pptx-toolkit: merge and compress PowerPoint decks.

A small tkinter front-end over the exact same functions the CLI uses
(:func:`pptx_toolkit.merge.merge_presentations` and
:func:`pptx_toolkit.compress.compress_presentation`). Everything runs
locally; files are never uploaded.

Run it with ``pptx-toolkit-gui`` (installed with the package) or
``python -m pptx_toolkit.gui``. The downloadable desktop builds on the
GitHub Releases page are this module packaged with PyInstaller.

Disclosure: this tool is made by the team behind AIPPT.org. The same
merge/compress tools run free in the browser at
https://aippt.org/merge-ppt and https://aippt.org/compress-ppt
(no sign-up, no watermark, processed locally in the browser).

The pure helpers in this module (validation, formatting, the merge /
compress wrappers) do not import tkinter, so they can be unit-tested
headlessly; tkinter is imported lazily inside :func:`main`.
"""

from __future__ import annotations

import os
import sys
import threading
import webbrowser

from . import __version__
from .compress import compress_presentation
from .merge import merge_presentations

APP_NAME = "pptx-toolkit Desktop"
MERGE_URL = "https://aippt.org/merge-ppt"
COMPRESS_URL = "https://aippt.org/compress-ppt"
DISCLOSURE = (
    "Made by the team behind AIPPT.org. Prefer no install? The same tools "
    "run free in your browser (no sign-up, no watermark, local processing):"
)


# ---------------------------------------------------------------------------
# Pure helpers (no tkinter) -- reused by the GUI and covered by tests.
# ---------------------------------------------------------------------------

def human_size(num_bytes: int) -> str:
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} GB"


def validate_pptx_paths(paths: list[str], *, minimum: int) -> list[str]:
    """Return cleaned paths or raise ValueError with a user-facing message."""
    cleaned = [p for p in (str(p).strip() for p in paths) if p]
    if len(cleaned) < minimum:
        raise ValueError(
            f"choose at least {minimum} .pptx file(s) first"
            if minimum > 1
            else "choose a .pptx file first"
        )
    for path in cleaned:
        if not path.lower().endswith(".pptx"):
            raise ValueError(f"not a .pptx file: {path}")
        if not os.path.isfile(path):
            raise ValueError(f"input file not found: {path}")
    return cleaned


def validate_output_path(output: str, inputs: list[str]) -> str:
    output = (output or "").strip()
    if not output:
        raise ValueError("choose where to save the output .pptx first")
    if not output.lower().endswith(".pptx"):
        output += ".pptx"
    if os.path.abspath(output) in {os.path.abspath(p) for p in inputs}:
        raise ValueError("output must be a different file from the input(s)")
    return output


def parse_compress_options(max_dimension_text: str, quality_text: str) -> tuple[int, int]:
    try:
        max_dimension = int(str(max_dimension_text).strip())
    except ValueError:
        raise ValueError("max image dimension must be a whole number of pixels") from None
    try:
        quality = int(str(quality_text).strip())
    except ValueError:
        raise ValueError("JPEG quality must be a whole number from 1 to 95") from None
    if max_dimension < 16:
        raise ValueError("max image dimension must be at least 16 px")
    if not 1 <= quality <= 95:
        raise ValueError("JPEG quality must be between 1 and 95")
    return max_dimension, quality


def run_merge(inputs: list[str], output: str) -> str:
    """Merge decks (same logic as ``pptx-toolkit merge``); return a summary."""
    inputs = validate_pptx_paths(inputs, minimum=2)
    output = validate_output_path(output, inputs)
    total = merge_presentations(inputs, output)
    size = os.path.getsize(output)
    return f"Merged {len(inputs)} files ({total} slides) -> {output} ({human_size(size)})"


def run_compress(
    input_path: str,
    output: str,
    max_dimension_text: str = "1920",
    quality_text: str = "80",
) -> str:
    """Compress a deck (same logic as ``pptx-toolkit compress``)."""
    inputs = validate_pptx_paths([input_path], minimum=1)
    output = validate_output_path(output, inputs)
    max_dimension, quality = parse_compress_options(max_dimension_text, quality_text)
    before, after, count = compress_presentation(
        inputs[0], output, max_dimension=max_dimension, quality=quality
    )
    saved = before - after
    pct = (saved / before * 100) if before else 0.0
    return (
        f"Re-encoded {count} image(s)\n"
        f"Before: {human_size(before)}\n"
        f"After:  {human_size(after)}\n"
        f"Saved:  {human_size(saved)} ({pct:.1f}%)\n"
        f"Saved to: {output}"
    )


def self_test() -> str:
    """Headless smoke check used by packaged builds (``--self-test``)."""
    assert human_size(512) == "512 B"
    assert parse_compress_options("1920", "80") == (1920, 80)
    return f"{APP_NAME} {__version__} self-test OK"


# ---------------------------------------------------------------------------
# tkinter GUI (imported lazily so the helpers above stay headless-testable)
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in argv:
        print(self_test())
        return 0
    if "--version" in argv:
        print(f"{APP_NAME} {__version__}")
        return 0

    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title(f"{APP_NAME} {__version__}")
    root.minsize(640, 520)

    status = tk.StringVar(value="Local only — your files are never uploaded.")
    merge_files: list[str] = []

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True, padx=10, pady=(10, 4))

    # --- Merge tab ---------------------------------------------------------
    merge_tab = ttk.Frame(notebook, padding=10)
    notebook.add(merge_tab, text="Merge decks")
    ttk.Label(
        merge_tab,
        text="Combine two or more .pptx decks into one, in list order.\n"
        "The first deck provides the theme and slide size.",
    ).pack(anchor="w")
    merge_list = tk.Listbox(merge_tab, height=8)
    merge_list.pack(fill="both", expand=True, pady=8)
    merge_output = tk.StringVar()

    def refresh_merge_list() -> None:
        merge_list.delete(0, "end")
        for path in merge_files:
            merge_list.insert("end", path)

    def add_merge_files() -> None:
        chosen = filedialog.askopenfilenames(
            title="Choose .pptx decks to merge",
            filetypes=[("PowerPoint decks", "*.pptx"), ("All files", "*.*")],
        )
        merge_files.extend(chosen)
        refresh_merge_list()

    def move_merge(delta: int) -> None:
        sel = merge_list.curselection()
        if not sel:
            return
        i = sel[0]
        j = i + delta
        if 0 <= j < len(merge_files):
            merge_files[i], merge_files[j] = merge_files[j], merge_files[i]
            refresh_merge_list()
            merge_list.selection_set(j)

    def remove_merge() -> None:
        sel = merge_list.curselection()
        if sel:
            del merge_files[sel[0]]
            refresh_merge_list()

    row = ttk.Frame(merge_tab)
    row.pack(fill="x")
    ttk.Button(row, text="Add decks…", command=add_merge_files).pack(side="left")
    ttk.Button(row, text="Move up", command=lambda: move_merge(-1)).pack(side="left", padx=4)
    ttk.Button(row, text="Move down", command=lambda: move_merge(1)).pack(side="left")
    ttk.Button(row, text="Remove", command=remove_merge).pack(side="left", padx=4)
    out_row = ttk.Frame(merge_tab)
    out_row.pack(fill="x", pady=(10, 4))
    ttk.Label(out_row, text="Save merged deck as:").pack(side="left")
    ttk.Entry(out_row, textvariable=merge_output).pack(
        side="left", fill="x", expand=True, padx=6
    )
    ttk.Button(
        out_row,
        text="Browse…",
        command=lambda: merge_output.set(
            filedialog.asksaveasfilename(
                title="Save merged deck",
                defaultextension=".pptx",
                filetypes=[("PowerPoint decks", "*.pptx")],
            )
            or merge_output.get()
        ),
    ).pack(side="left")

    # --- Compress tab ------------------------------------------------------
    compress_tab = ttk.Frame(notebook, padding=10)
    notebook.add(compress_tab, text="Compress deck")
    ttk.Label(
        compress_tab,
        text="Shrink a deck by downscaling and re-encoding its embedded\n"
        "images. Layout, text and slide order are never touched.",
    ).pack(anchor="w")
    compress_input = tk.StringVar()
    compress_output = tk.StringVar()
    max_dim = tk.StringVar(value="1920")
    quality = tk.StringVar(value="80")

    def pick_compress_input() -> None:
        chosen = filedialog.askopenfilename(
            title="Choose a .pptx deck to compress",
            filetypes=[("PowerPoint decks", "*.pptx"), ("All files", "*.*")],
        )
        if chosen:
            compress_input.set(chosen)
            if not compress_output.get():
                base, _ext = os.path.splitext(chosen)
                compress_output.set(base + "-small.pptx")

    for label, var, browse in (
        ("Deck to compress:", compress_input, pick_compress_input),
        (
            "Save compressed deck as:",
            compress_output,
            lambda: compress_output.set(
                filedialog.asksaveasfilename(
                    title="Save compressed deck",
                    defaultextension=".pptx",
                    filetypes=[("PowerPoint decks", "*.pptx")],
                )
                or compress_output.get()
            ),
        ),
    ):
        r = ttk.Frame(compress_tab)
        r.pack(fill="x", pady=(10, 0))
        ttk.Label(r, text=label, width=26).pack(side="left")
        ttk.Entry(r, textvariable=var).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(r, text="Browse…", command=browse).pack(side="left")

    opt_row = ttk.Frame(compress_tab)
    opt_row.pack(fill="x", pady=(12, 0))
    ttk.Label(opt_row, text="Max image dimension (px):").pack(side="left")
    ttk.Entry(opt_row, textvariable=max_dim, width=8).pack(side="left", padx=(4, 16))
    ttk.Label(opt_row, text="JPEG quality (1–95):").pack(side="left")
    ttk.Entry(opt_row, textvariable=quality, width=6).pack(side="left", padx=4)

    # --- Shared result / status / disclosure -------------------------------
    result = tk.Text(root, height=6, wrap="word")
    result.pack(fill="x", padx=10, pady=4)

    def show(text: str) -> None:
        result.delete("1.0", "end")
        result.insert("end", text)
        status.set("Done.")

    def run_in_thread(work) -> None:
        status.set("Working…")

        def target() -> None:
            try:
                summary = work()
            except Exception as exc:  # show a clean error, not a traceback
                root.after(0, lambda: (status.set("Error."), messagebox.showerror(APP_NAME, str(exc))))
            else:
                root.after(0, lambda: show(summary))

        threading.Thread(target=target, daemon=True).start()

    ttk.Button(
        merge_tab,
        text="Merge decks",
        command=lambda: run_in_thread(lambda: run_merge(list(merge_files), merge_output.get())),
    ).pack(anchor="w", pady=(10, 0))
    ttk.Button(
        compress_tab,
        text="Compress deck",
        command=lambda: run_in_thread(
            lambda: run_compress(
                compress_input.get(), compress_output.get(), max_dim.get(), quality.get()
            )
        ),
    ).pack(anchor="w", pady=(14, 0))

    ttk.Label(root, textvariable=status).pack(anchor="w", padx=10)
    ttk.Label(root, text=DISCLOSURE, wraplength=620).pack(anchor="w", padx=10, pady=(6, 0))
    links = ttk.Frame(root)
    links.pack(anchor="w", padx=10, pady=(2, 10))
    for text, url in (("aippt.org/merge-ppt", MERGE_URL), ("aippt.org/compress-ppt", COMPRESS_URL)):
        label = ttk.Label(links, text=text, foreground="#0563c1", cursor="hand2")
        label.pack(side="left", padx=(0, 16))
        label.bind("<Button-1>", lambda _e, u=url: webbrowser.open(u))

    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
