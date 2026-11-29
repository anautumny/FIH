"""FIH character preview. Python + Pygame only; no other asset pack required."""
from pathlib import Path
import pygame

ROOT = Path(__file__).resolve().parent
SIZE = (480, 270)
CHARACTERS = ('boy', 'girl')
NPCS = ('rod_merchant', 'fish_merchant', 'harbor_guide')


def load_animation(folder):
    return [pygame.image.load(str(path)).convert_alpha()
            for path in sorted(folder.glob('*.png'))]


def main():
    pygame.init()
    screen = pygame.display.set_mode((1440, 810))
    pygame.display.set_caption('FIH | Character animation preview')
    canvas = pygame.Surface(SIZE).convert()
    font = pygame.font.Font(None, 16)
    clock = pygame.time.Clock()
    actors = {name: {state: load_animation(ROOT / 'assets' / 'characters' / name / state)
                     for state in ('idle', 'walk')} for name in CHARACTERS}
    npcs = {name: load_animation(ROOT / 'assets' / 'npcs' / name / 'idle') for name in NPCS}
    selected = 0
    x = 215.0
    facing = 1
    elapsed = 0.0
    walk_time = 0.0
    running = True
    while running:
        dt = min(clock.tick(60) / 1000, 0.1)
        elapsed += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_1:
                    selected = 0
                elif event.key == pygame.K_2:
                    selected = 1
        keys = pygame.key.get_pressed()
        direction = int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        if direction:
            facing = direction
            x = max(16, min(464, x + direction * 70 * dt))
            walk_time += dt
            frames = actors[CHARACTERS[selected]]['walk']
            frame = frames[int(walk_time * 8) % len(frames)]
        else:
            walk_time = 0.0
            frames = actors[CHARACTERS[selected]]['idle']
            frame = frames[int(elapsed % 2.0 > 1.87)]
        if facing < 0:
            frame = pygame.transform.flip(frame, True, False)
        canvas.fill('#accbd5')
        pygame.draw.rect(canvas, '#9ba66c', (0, 176, 480, 8))
        pygame.draw.rect(canvas, '#a57b5e', (0, 184, 480, 86))
        for i, name in enumerate(NPCS):
            npc_x = (62, 130, 408)[i]
            npc_frame = npcs[name][int((elapsed + i * .6) % 2.0 > 1.87)]
            canvas.blit(npc_frame, (npc_x - 16, 144))
            label = font.render(name.replace('_', ' ').title(), False, '#45332e')
            canvas.blit(label, (npc_x - label.get_width() // 2, 182))
        canvas.blit(frame, (int(x) - 16, 144))
        label = font.render(CHARACTERS[selected].title(), False, '#45332e')
        canvas.blit(label, (int(x) - label.get_width() // 2, 128))
        for i, line in enumerate(('FIH / 02 Character animation test', 'A / D or arrows: walk   1: Boy   2: Girl   Esc: Quit')):
            canvas.blit(font.render(line, False, '#45332e'), (8, 8 + i * 15))
        pygame.transform.scale(canvas, screen.get_size(), screen)
        pygame.display.flip()
    pygame.quit()


if __name__ == '__main__':
    main()
