"""One cache for original images, nearest-neighbor variants, fonts and data."""
from __future__ import annotations

import json
from pathlib import Path

import pygame

from fih.core.config import ROOT


class AssetError(RuntimeError):
    """A required project resource could not be loaded."""


class AssetManager:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve()
        self._images = {}
        self._variants = {}
        self._icons = {}
        self._rod_visuals = {}
        self._animations = {}
        self._json = {}
        self._fonts = {}
        self._keys = {}

    def key(self, relative):
        raw = str(relative).replace("\\", "/")
        if raw not in self._keys:
            self._keys[raw] = self.resolve(relative).relative_to(self.root).as_posix()
        return self._keys[raw]

    def resolve(self, relative):
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root):
            raise AssetError(f"Resource must stay inside project: {relative}")
        return path

    def image(self, relative, size=None, flip_x=False):
        key = self.key(relative)
        if key not in self._images:
            try:
                self._images[key] = pygame.image.load(str(self.root / key)).convert_alpha()
            except (pygame.error, OSError) as exc:
                raise AssetError(f"Cannot load image {key}: {exc}") from exc
        source = self._images[key]
        if size is None and not flip_x:
            return source
        variant = (key, tuple(size) if size else source.get_size(), flip_x)
        if variant not in self._variants:
            result = source
            if size and tuple(size) != source.get_size():
                result = pygame.transform.scale(result, size)
            if flip_x:
                result = pygame.transform.flip(result, True, False)
            self._variants[variant] = result
        return self._variants[variant]

    def animation(self, folder, flip_x=False):
        key = (str(folder), flip_x)
        if key not in self._animations:
            paths = sorted(self.resolve(folder).glob("[0-9][0-9].png"))
            if not paths or [p.stem for p in paths] != [f"{n:02}" for n in range(len(paths))]:
                raise AssetError(f"Missing or non-contiguous animation: {folder}")
            self._animations[key] = tuple(self.image(p.relative_to(self.root), flip_x=flip_x)
                                          for p in paths)
        return self._animations[key]

    def json(self, relative):
        key = self.key(relative)
        if key not in self._json:
            try:
                self._json[key] = json.loads((self.root / key).read_text(encoding="utf-8"))
            except (ValueError, OSError) as exc:
                raise AssetError(f"Cannot load JSON {key}: {exc}") from exc
        return self._json[key]

    def font(self, size):
        # Use hand-tuned bitmap strikes, never shrink a general-purpose font.
        # Loading BDF directly preserves each stroke at its authored pixel size.
        width, height = (4, 6) if size <= 6 else (5, 8) if size <= 8 else (6, 12) if size <= 12 else (8, 16) if size <= 20 else (12, 24)
        if height not in self._fonts:
            path = self.resolve('assets/fonts/misc-fixed/4x6.bdf' if height == 6 else f'assets/fonts/spleen/spleen-{width}x{height}.bdf')
            try:
                self._fonts[height] = pygame.font.Font(str(path), height)
            except (pygame.error, OSError) as exc:
                raise AssetError(f'Cannot load pixel font {path.name}: {exc}') from exc
        return self._fonts[height]

    def fitted(self, relative, bounds):
        source = self.image(relative)
        ratio = min(bounds[0] / source.get_width(), bounds[1] / source.get_height())
        size = (max(1, round(source.get_width() * ratio)), max(1, round(source.get_height() * ratio)))
        return self.image(relative, size)

    def icon(self, relative, bounds):
        """Fit visible item pixels, not transparent canvas margins; cache once."""
        key=(self.key(relative),tuple(bounds))
        if key not in self._icons:
            source=self.image(relative)
            visible=source.get_bounding_rect()
            if not visible.width or not visible.height:
                self._icons[key]=pygame.Surface((1,1),pygame.SRCALPHA)
            else:
                ratio=min(bounds[0]/visible.width,bounds[1]/visible.height)
                size=(max(1,round(visible.width*ratio)),max(1,round(visible.height*ratio)))
                self._icons[key]=pygame.transform.scale(source.subsurface(visible),size)
        return self._icons[key]

    def rod_visual(self,rod):
        from fih.world.motion import RodVisual
        if rod['id'] not in self._rod_visuals:
            self._rod_visuals[rod['id']]=RodVisual(self,rod)
        return self._rod_visuals[rod['id']]
