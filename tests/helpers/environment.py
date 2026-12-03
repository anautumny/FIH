"""Geometry checks for environment regression tests."""

from pathlib import Path

INVARIANTS = ('id', 'world_size', 'viewport', 'ground_y', 'walk_bounds', 'spawn', 'npcs', 'fishing_zones')

def footprint(image):
    rect = image.get_bounding_rect()
    xs = [x for x in range(image.get_width()) for y in range(max(rect.top, rect.bottom-2), rect.bottom)
          if image.get_at((x, y)).a]
    return min(xs), max(xs), image.get_height() - rect.bottom

def natural(path):
    return any(word in Path(path).stem for word in ('grass', 'mangrove', 'palm', 'pine', 'flower', 'fern', 'bush', 'tree', 'rock', 'crystal'))
