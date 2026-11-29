"""Normalize the imagegen polish to the approved sprite's size, palette and mask."""
from collections import Counter
import os
from pathlib import Path

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import pygame

ROOT = Path(__file__).resolve().parents[1]


def main():
    pygame.display.init()
    pygame.display.set_mode((1, 1))
    try:
        folder = ROOT / 'assets/environments/balaring_harbor/enhanced/buildings'
        original = pygame.image.load(str(folder / 'rod_shop.png')).convert_alpha()
        source = pygame.image.load(str(ROOT / 'artwork/source/rod_shop_polish_v4.png')).convert_alpha()
        native = original.copy()
        crop = source.subsurface(source.get_bounding_rect(min_alpha=128))
        bounds = original.get_bounding_rect()
        native.blit(pygame.transform.scale(crop, bounds.size), bounds)
        pixels = iter(pygame.image.tobytes(original, 'RGBA'))
        palette = [color[:3] for color, _ in Counter(zip(pixels, pixels, pixels, pixels)).most_common() if color[3]]
        indexed = pygame.Surface(original.get_size(), depth=8)
        indexed.set_palette((palette * (256 // len(palette) + 1))[:256])
        indexed.blit(native, (0, 0))
        result = indexed.convert_alpha()
        # Preserve original structure, window glass, rod sign and alpha exactly.
        for y in range(original.get_height()):
            for x in range(original.get_width()):
                color = original.get_at((x, y))
                if not color.a or (color.r < 110 and color.g < 110) or (color.b > color.r + 15 and color.g > color.r + 15) or pygame.Rect(42, 38, 30, 20).collidepoint(x, y):
                    result.set_at((x, y), color)
        assert pygame.image.tobytes(result, 'RGBA')[3::4] == pygame.image.tobytes(original, 'RGBA')[3::4]
        output = folder / 'rod_shop_detail_v4.png'
        pygame.image.save(result, str(output))
        print('Prepared', output, result.get_size(), 'with original palette and alpha.')
    finally:
        pygame.quit()


if __name__ == '__main__':
    main()
