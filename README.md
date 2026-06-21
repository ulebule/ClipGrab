# ClipGrab

An **MCP server** that saves the image currently on the system clipboard to a
file (PNG or JPG).

## Why

Many AI agents can read image **files** but cannot access the system clipboard.
ClipGrab bridges that gap: copy an image (e.g. a screenshot), call the tool, and
get back a path to a saved image on disk that the agent can open.

By default the image is saved to the **current working directory** — the folder
the agent runs from.

## Requirements

- Python 3.10+
- Python packages (see `requirements.txt`): `Pillow`, `mcp[cli]`
- Linux only: `wl-clipboard` (`wl-paste`) or `xclip` for the clipboard fallback.

## Setup

```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
```

## Tools

- `save_clipboard_image(directory?, filename?, image_format?)` → saves the
  clipboard image and returns the absolute path.
  - `directory` — defaults to the current working directory (created if missing).
    Can also be set via the `CLIPGRAB_DEFAULT_DIR` environment variable.
  - `filename` — defaults to a timestamped name (`clipboard-YYYYMMDD-HHMMSS`).
  - `image_format` — `"png"` (default) or `"jpg"`.
- `clipboard_has_image()` → returns `true`/`false`.

## Run manually (stdio)

```bash
./.venv/bin/python mcp_server.py
```

## VS Code configuration

A ready-to-use config lives in `.vscode/mcp.json`:

```jsonc
{
  "servers": {
    "clipgrab": {
      "command": "/absolute/path/to/.venv/bin/python",
      "args": ["/absolute/path/to/mcp_server.py"],
      "cwd": "${workspaceFolder}"
    }
  }
}
```

Then open `.vscode/mcp.json` and start the `clipgrab` server (or use the Command
Palette → "MCP: List Servers").

## Technical notes

- **Cross-platform image grab**: Pillow `ImageGrab.grabclipboard()` (Windows /
  macOS, and Linux with a recent Pillow). On Linux it falls back to `wl-paste` /
  `xclip`.

## License

MIT
