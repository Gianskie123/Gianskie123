"""Shared look for every chart: one palette per colour scheme and one font.

README embeds each chart twice (<picture> with prefers-color-scheme), so every
script renders the same drawing with a dark and a light palette.
"""
from pathlib import Path
from typing import Callable

FONT = "'Segoe UI', -apple-system, Helvetica, Arial, sans-serif"

THEMES = {
    "dark":  dict(ink="#e6edf3", muted="#8b949e", faint="#30363d", acc="#f59e0b", accop=".14", track="#21262d"),
    "light": dict(ink="#1f2328", muted="#59636e", faint="#d1d9e0", acc="#d97706", accop=".12", track="#eaeef2"),
}

def write_pair(out_dir: Path, stem: str, render: Callable[[dict], str]) -> None:
    """Write <stem>-dark.svg and <stem>-light.svg into out_dir."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, palette in THEMES.items():
        (out_dir / f"{stem}-{name}.svg").write_text(render(palette), encoding="utf-8")
