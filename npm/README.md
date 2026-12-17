# pptx-toolkit

Merge several `.pptx` decks into one, and compress a deck by shrinking
the images embedded in it — from the command line, fully locally.
No GUI, no uploads, no account.

This npm package is a thin Node wrapper around the Python
[pptx-toolkit](https://pypi.org/project/pptx-toolkit/) package, which
does the actual work. On first run, if the Python package is not found,
the wrapper installs it for you (`pip install --user
pptx-toolkit==0.2.1`; on externally-managed Pythons it falls back to a
private venv under `~/.cache/pptx-toolkit/venv`) and then forwards
your arguments to it.

## Requirements

- Node.js 18 or newer
- **Python 3.10 or newer** on your `PATH` (as `python3`, or `python`
  on Windows)

## Usage

Run it without installing:

```bash
npx pptx-toolkit merge part1.pptx part2.pptx part3.pptx -o combined.pptx
npx pptx-toolkit compress keynote.pptx -o keynote-small.pptx
```

Or install it globally:

```bash
npm install -g pptx-toolkit
pptx-toolkit merge part1.pptx part2.pptx -o combined.pptx
pptx-toolkit compress deck.pptx -o deck-small.pptx --max-dimension 1600 --quality 75
pptx-toolkit --help
```

- `merge` — combine two or more decks into a single file, slides in
  the order you list the inputs. The first file provides the theme,
  slide size and master layouts.
- `compress` — downscale oversized embedded images (default: nothing
  wider or taller than 1920 px) and re-encode them. Layout, text and
  slide order are never touched, and the output file never grows.

Prefer Python directly? `pip install pptx-toolkit` gives you the same
commands without Node.

## About the maker

Made by Jimmy, the maker of [AIPPT.org](https://aippt.org). The same
tools also run free in your browser — no sign-up, no watermark, files
processed locally:

- Merge PPTX online: https://aippt.org/merge-ppt
- Compress PPTX online: https://aippt.org/compress-ppt

Source, issues and the GitHub Action version:
https://github.com/dunwar/pptx-toolkit

## License

MIT
