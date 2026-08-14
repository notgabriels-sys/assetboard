# Assetboard

Assetboard is a small offline CLI for checking a **declared** release-asset handoff against the explicit local files you point it at. It builds a portable inventory of filenames, extensions, byte counts, SHA-256 fingerprints, and review state for cover, social, press, label, or other delivery assets.

It complements artwork-export tools: use it when the real question is “does this declared handoff contain the right local files, in the expected form, and has each asset been reviewed?”

Assetboard never edits, copies, uploads, renames, or visually judges your files. It reads only the relative assets explicitly listed in a TOML plan under the root directory you provide at runtime.

## What it checks

- Each declared asset ID is case-insensitively unique and positions are contiguous from `1`.
- Each `relative_path` is a safe POSIX-relative path, without absolute paths, backslashes, or `..` traversal.
- Each asset declares one or more dotted `allowed_extensions`, such as `.png` or `.jpg`.
- Each asset has explicit `draft`, `review`, or `locked` state.
- Under the chosen root, an asset is present as a file and its extension matches its own declared accepted set.
- Asset SHA-256 and byte count are calculated only after the resolved file remains inside the selected root.
- A symlink that resolves outside the selected root is reported as `outside_root` and is not hashed.

## What it does **not** check

Assetboard does not inspect image dimensions, alpha, color, typography, visual quality, video/audio content, rights, licensing, metadata, public publication, or release readiness. A `declared` result means only that the listed local files meet the listed file-level rules and are marked `locked`.

## Install

Assetboard requires Python 3.11 or later.

```bash
python -m pip install .
```

For development:

```bash
python -m pip install -e .
python -m pytest -q
```

## Quick start

Copy the fictional declaration, then point it to a real local asset root that contains the listed relative files:

```bash
cp examples/assetboard-example.toml release-assets.toml
assetboard check release-assets.toml --root /path/to/release-assets
```

Build a new portable review bundle:

```bash
assetboard build release-assets.toml \
  --root /path/to/release-assets \
  --output review/assetboard-pass
```

`build` refuses to overwrite an existing output directory. The shipped example is a declaration only; it is intentionally incomplete until you supply a root containing matching files.

## Plan format

Every plan contains one `[release]` table and one or more `[[assets]]` tables.

```toml
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared release-asset handoff requirements."

[[assets]]
id = "front-cover"
position = 1
relative_path = "artwork/front-cover.png"
role = "Front cover"
allowed_extensions = [".png", ".jpg"]
state = "locked"
notes = ""
```

| Field | Meaning |
| --- | --- |
| `title`, `artist` | Declared release context for the review bundle. |
| `requirements_basis` | Human-readable source for the declared handoff requirements. |
| `id` | A case-insensitively unique stable asset identifier. |
| `position` | A unique, contiguous handoff order beginning at `1`. |
| `relative_path` | Required safe POSIX-relative file path below the `--root` directory. No absolute path, backslash, or `..` segment is allowed. |
| `role` | Human description such as `Front cover`, `Press image`, or `Portrait social asset`. |
| `allowed_extensions` | One or more user-declared dotted extensions accepted for this individual asset. Assetboard has no built-in platform specs. |
| `state` | `draft`, `review`, or `locked`. Every declared asset must be `locked` for status `declared`. |
| `notes` | Optional review context. |

## Outputs

`assetboard build` writes exactly three files into the new output directory:

| File | Use |
| --- | --- |
| `ASSET_BOARD.md` | Human-readable declared/observed asset matrix and unresolved items. |
| `asset-inventory.csv` | Portable spreadsheet table of declared and observed file facts. |
| `manifest.json` | Portable metadata, statuses, relative paths, observed hashes, and SHA-256/byte count for the generated artifacts. |

The outputs never include the absolute `--root` path and do not contain copies of source assets.

## Exit codes

| Code | Meaning |
| ---: | --- |
| `0` | The plan is valid; every asset is present inside the selected root, matches its declared extension set, and is `locked`. |
| `2` | The plan is valid but one or more assets are missing, not a file, outside the selected root, have a declared extension mismatch, or remain `draft`/`review`. `build` still writes a review bundle. |
| `1` | The plan/root is invalid or the requested review output cannot be written. |

## Boundary

Assetboard is a local handoff preflight, not an artwork-approval or release-certification system. Verify the actual asset appearance, target dimensions, rights, licensing, and platform upload result in their relevant tools and workflows.

## License

[MIT](LICENSE)
