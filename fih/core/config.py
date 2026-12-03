"""Shared settings. All paths are anchored to the project, never the caller's cwd."""
from dataclasses import dataclass, field
from pathlib import Path
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
INTERNAL_SIZE = (480, 270)
DEFAULT_WINDOW_SIZE = (1440, 810)
FPS = 60
MAX_FRAME_SECONDS = 0.1
TITLE = "FIH — Fish, Index, Hunt"


def default_save_path():
    if getattr(sys,'frozen',False):
        local=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'AppData'/'Local')
        return local/'FIH'/'saves'/'progress.json'
    return ROOT/'saves'/'progress.json'


@dataclass(frozen=True)
class Config:
    root: Path = ROOT
    window_size: tuple[int, int] = DEFAULT_WINDOW_SIZE
    save_path: Path = field(default_factory=default_save_path)
    audio_enabled: bool = True


def viewport(window_size):
    """Fit the whole canvas, using crisp integer scaling whenever possible."""
    width, height = INTERNAL_SIZE
    scale = min(window_size[0] / width, window_size[1] / height)
    if scale >= 1:
        scale = int(scale)
    size = (max(1, int(width * scale)), max(1, int(height * scale)))
    return ((window_size[0] - size[0]) // 2,
            (window_size[1] - size[1]) // 2, *size)


def fit_window_size(requested, desktop):
    """Leave space for the title bar, taskbar and window borders."""
    available = (max(1, desktop[0] - 64), max(1, desktop[1] - 96))
    scale = min(1, available[0] / requested[0], available[1] / requested[1])
    return tuple(max(1, int(side * scale)) for side in requested)
