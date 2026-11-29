"""Shared settings. All paths are anchored to the project, never the caller's cwd."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTERNAL_SIZE = (480, 270)
DEFAULT_WINDOW_SIZE = (1440, 810)
FPS = 60
MAX_FRAME_SECONDS = 0.1
TITLE = "FIH — Fish, Index, Hunt"


@dataclass(frozen=True)
class Config:
    root: Path = ROOT
    window_size: tuple[int, int] = DEFAULT_WINDOW_SIZE
    save_path: Path = ROOT / "saves" / "progress.json"
    audio_enabled: bool = True


def viewport(window_size):
    """Largest integer-scaled viewport that fits, centered in the window."""
    width, height = INTERNAL_SIZE
    scale = max(1, min(window_size[0] // width, window_size[1] // height))
    size = (width * scale, height * scale)
    return ((window_size[0] - size[0]) // 2,
            (window_size[1] - size[1]) // 2, *size)
