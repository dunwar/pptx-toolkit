# pptx-toolkit

<!-- mcp-name: io.github.dunwar/pptx-toolkit -->

A tiny command-line toolkit for PowerPoint files: **merge** several `.pptx` decks into one, and **compress** a deck by shrinking the images embedded in it.

No uploads, no account — two small commands (plus an optional desktop GUI) that run locally on your own files.

## Features

- `merge` — combine two or more decks into a single file, slides in the order you list the inputs. Text, shapes and embedded pictures are carried over.
- `compress` — downscale oversized embedded images (default: nothing wider or taller than 1920 px) and re-encode them, which typically cuts photo-heavy decks by 80–97%. Layout, text and slide order are never touched.

## Installation

Requires Python 3.10 or newer.

```bash
pip install pptx-toolkit
```

Or from a clone of this repository:

```bash
git clone https://github.com/dunwar/pptx-toolkit.git
cd pptx-toolkit
pip install .
```

The only runtime dependencies are [python-pptx](https://python-pptx.readthedocs.io/) and [Pillow](https://pillow.readthedocs.io/).

## Usage

### Merge

```bash
pptx-toolkit merge part1.pptx part2.pptx part3.pptx -o combined.pptx
# Merged 3 files (24 slides) -> combined.pptx (3.1 MB)
```

The first file provides the theme, slide size and master layouts for the combined deck (see Limitations).

### Compress

```bash
pptx-toolkit compress keynote.pptx -o keynote-small.pptx
# Re-encoded 14 image(s)
# Before: 18.6 MB
# After:  2.3 MB
# Saved:  16.3 MB (87.6%)
```

Options:

```bash
pptx-toolkit compress deck.pptx -o deck-small.pptx --max-dimension 1600 --quality 75
```

- `--max-dimension N` — downscale any image whose width or height exceeds `N` pixels (default `1920`). Aspect ratio is preserved; images are never enlarged.
- `--quality 1-95` — JPEG quality used when re-encoding (default `80`).

PNG images with transparency stay PNG (downscaled and optimized); opaque PNGs, BMPs and TIFFs are converted to JPEG. Vector images (EMF/WMF/SVG) and GIFs are left as they are.

Run `pptx-toolkit --help`, `pptx-toolkit merge --help` or `pptx-toolkit compress --help` for the full reference.

## MCP server (for AI agents)

With the `[mcp]` extra, pptx-toolkit also runs as a local
[Model Context Protocol](https://modelcontextprotocol.io/) stdio server
exposing `merge_pptx` and `compress_pptx` tools — still fully local, files
are never uploaded:

```bash
pip install "pptx-toolkit[mcp]"
pptx-toolkit-mcp
```

```json
{
  "mcpServers": {
    "pptx-toolkit": {
      "command": "uvx",
      "args": ["--from", "pptx-toolkit[mcp]", "pptx-toolkit-mcp"]
    }
  }
}
```

An agent skill description lives in [SKILL.md](SKILL.md).

## GitHub Action

Use it in a workflow to merge or compress decks in CI:

```yaml
- uses: actions/checkout@v4
- uses: dunwar/pptx-toolkit@v0.2.1
  with:
    args: merge part1.pptx part2.pptx -o combined.pptx
```

The `args` input is passed straight to the CLI, so
`args: compress deck.pptx -o deck-small.pptx` works too. An optional
`version` input selects the PyPI release to install (default `0.2.1`).

## npm

A thin Node wrapper (Node 18+, still needs Python 3.10+ on `PATH`; it
installs the Python package on first run if needed) lives in
[`npm/`](npm/):

```bash
npx pptx-toolkit merge part1.pptx part2.pptx -o combined.pptx
npx pptx-toolkit compress keynote.pptx -o keynote-small.pptx
```

## Desktop app (GUI)

Prefer clicking to typing? Download the desktop build for your OS from
the [latest GitHub Release](https://github.com/dunwar/pptx-toolkit/releases/latest)
— no Python needed:

| OS | Asset | Run |
| --- | --- | --- |
| Windows | `pptx-toolkit-desktop-windows.zip` | Unzip, run `pptx-toolkit-desktop.exe` |
| macOS | `pptx-toolkit-desktop-macos.zip` | Unzip, open `pptx-toolkit-desktop.app` |
| Linux | `pptx-toolkit-desktop-linux.zip` | Unzip, `chmod +x pptx-toolkit-desktop`, run it |

The window has **Merge decks** (add decks, reorder, pick the output) and
**Compress deck** (max image dimension + JPEG quality) tabs, using the
exact same merge/compress logic as the CLI. Files are processed locally
and never uploaded.

The builds are unsigned, so Windows SmartScreen may warn ("More info" →
"Run anyway") and macOS Gatekeeper may require right-click → "Open" the
first time. Prefer to build it yourself, or run the GUI from source?

```bash
pip install .            # from a clone of this repo
pptx-toolkit-gui         # or: python -m pptx_toolkit.gui

pip install pyinstaller  # build the standalone app yourself
pyinstaller --onefile --windowed --name pptx-toolkit-desktop desktop_main.py
```

> Disclosure: this tool is made by the team behind
> [AIPPT.org](https://aippt.org). Prefer no install at all? The same
> tools run free in your browser — [merge PPT](https://aippt.org/merge-ppt)
> and [compress PPT](https://aippt.org/compress-ppt) — no sign-up, no
> watermark, processed locally in the browser.

## Prefer a no-code version?

Prefer no-code? The same tools run free in your browser at https://aippt.org/merge-ppt and https://aippt.org/compress-ppt — no sign-up, no watermark. Files are processed locally in the browser there, too. Public benchmark data for the compressor (16 decks / 20 runs, table + CSV): https://aippt.org/benchmark.

## Limitations

- **Merge adopts the first deck's theme.** Copied slides are re-created on the first file's slide master and layouts (matched by layout position). A source deck built on a very different theme may come out with the first deck's fonts and colors, and slide size always follows the first file.
- **Exotic slide content may not survive a merge.** Animations, transitions, SmartArt, embedded video/audio and speaker notes are not guaranteed to copy; plain text, shapes, tables and pictures are.
- **Compress is lossy.** Re-encoding JPEGs and downscaling large images discards pixels. Keep your original if you need print-resolution images. Images are only ever replaced when the result is actually smaller — the output file never grows.
- Only `.pptx` (Office Open XML) files are supported — not legacy `.ppt`.

## Development

```bash
pip install -e .
python scripts/selftest.py   # builds sample decks and verifies merge + compress end to end
```

## Contributing

Issues and pull requests are welcome. Please keep the dependency list at python-pptx + Pillow, keep the two commands working exactly as documented, and run `scripts/selftest.py` before submitting — it must print `ALL CHECKS PASSED`. For anything bigger than a bug fix, opening an issue to discuss the approach first is appreciated.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 AIPPT.org.
