"""Shared environment asset preview. Python + Pygame only."""
from pathlib import Path
import json
import pygame

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets' / 'environments' / 'shared'
MAP = json.loads((ROOT / 'demo_map.json').read_text(encoding='utf-8'))
WIDTH, HEIGHT = MAP['viewport']
SCALE = 3


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH * SCALE, HEIGHT * SCALE))
    pygame.display.set_caption('FIH | Shared environment preview')
    canvas = pygame.Surface((WIDTH, HEIGHT)).convert()
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 14)
    cache = {}

    def load(path):
        if path not in cache:
            cache[path] = pygame.image.load(str(ASSETS / path)).convert_alpha()
        return cache[path]

    skies = ['morning', 'afternoon', 'sunset', 'night']
    sky_index = 0
    camera = 0.0
    elapsed = 0.0
    running = True
    while running:
        dt = min(clock.tick(60) / 1000.0, 0.1)
        elapsed += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif pygame.K_1 <= event.key <= pygame.K_4:
                    sky_index = event.key - pygame.K_1
        keys = pygame.key.get_pressed()
        direction = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(keys[pygame.K_LEFT] or keys[pygame.K_a])
        camera = max(0, min(MAP['world_size'][0] - WIDTH, camera + direction * 110 * dt))
        offset = int(camera)
        frame = int(elapsed * 3) % 3
        canvas.blit(load(f'sky/{skies[sky_index]}.png'), (0, 0))
        for tile in MAP['tiles']:
            x = tile['x'] - offset
            if x <= -16 or x >= WIDTH:
                continue
            path = tile['asset']
            if tile.get('animated'):
                path += f'/{frame:02}.png'
            canvas.blit(load(path), (x, tile['y']))
        for prop in MAP['props']:
            sprite = load(prop['asset'])
            canvas.blit(sprite, (prop['x'] - offset, prop['bottom'] - sprite.get_height()))
        if sky_index in (2, 3):
            tint = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            tint.fill((111, 55, 38, 28) if sky_index == 2 else (18, 26, 55, 75))
            canvas.blit(tint, (0, 0))
        pygame.draw.rect(canvas, (69, 51, 46), (4, 4, 280, 16))
        canvas.blit(font.render('A/D: scroll   1-4: change sky   Esc: quit', False, (245, 230, 204)), (8, 8))
        pygame.transform.scale(canvas, screen.get_size(), screen)
        pygame.display.flip()
    pygame.quit()


if __name__ == '__main__':
    main()
