"""Lightweight static server for the built React frontend (optional).

For development with hot reload, run inside frontend/:
    npm install && npm run dev

To serve the production build (after `npm run build`):
    python3 backend/server.py
"""
from __future__ import annotations

import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST_DIR = ROOT.parent / "frontend" / "dist"


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main() -> None:
    if not DIST_DIR.exists():
        print("Build frontend first: cd frontend && npm install && npm run build")
        raise SystemExit(1)
    port = 8080
    handler = functools.partial(Handler, directory=str(DIST_DIR))
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    print(f"Crossword Engine UI running at http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
