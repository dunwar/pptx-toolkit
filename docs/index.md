# pptx-toolkit

A tiny command-line toolkit for PowerPoint files: merge decks and compress embedded images.

Source: <https://github.com/dunwar/pptx-toolkit>

## Install

Requires Python 3.10+ and the `python-pptx` and `Pillow` packages.

```bash
pip install -e .
```

## Usage

```bash
python -m pptx_toolkit --help
python -m pptx_toolkit merge a.pptx b.pptx -o merged.pptx
python -m pptx_toolkit compress deck.pptx -o deck-small.pptx --max-width 1600 --quality 80
```

- `merge` appends the slides of each input deck into one file, in the order given.
- `compress` re-encodes embedded raster images wider than `--max-width` as JPEG at the given `--quality`.

## Notes

- Merging copies slide shapes and their images; theme and master differences between decks are not reconciled.
- Compression only touches raster images (PNG/JPEG/BMP) above the width threshold; vector and already-small images are left alone.

## License

MIT. Built by [AIPPT.org](https://aippt.org).
