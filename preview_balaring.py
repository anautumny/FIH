"""Walkable Level 1 layout test. Requires FIH packs 01 and 02."""
from pathlib import Path
import json
import pygame

ROOT = Path(__file__).resolve().parent
MAP = json.loads((ROOT / 'data/level_01_balaring_harbor.json').read_text())
W, H = MAP['viewport']


def main():
    pygame.init()
    screen = pygame.display.set_mode((W * 3, H * 3))
    pygame.display.set_caption('FIH | Balaring Harbor')
    canvas = pygame.Surface((W, H)).convert()
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 14)
    cache = {}
    def img(path):
        if path not in cache:
            cache[path] = pygame.image.load(str(ROOT / path)).convert_alpha()
        return cache[path]
    def label(text, x, y):
        surface = font.render(text, False, (245, 230, 204))
        pygame.draw.rect(canvas, (69, 51, 46), (x-3, y-2, surface.get_width()+6, surface.get_height()+4))
        canvas.blit(surface, (x, y))
    sky = ['morning','afternoon','sunset','night']
    phase = 0
    x, feet = MAP['spawn']
    char = 'boy'
    face = 1
    elapsed = 0.0
    message = ''
    expires = 0
    running = True
    while running:
        dt = min(clock.tick(60) / 1000, 0.1)
        elapsed += dt
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE: running = False
                elif pygame.K_1 <= e.key <= pygame.K_4: phase = e.key - pygame.K_1
                elif e.key == pygame.K_TAB: char = 'girl' if char == 'boy' else 'boy'
                elif e.key == pygame.K_e:
                    near = min(MAP['npcs'], key=lambda n:abs(x-n['x']))
                    if abs(x-near['x']) <= 28:
                        message = {'guide':'Guide: complete the fish index to unlock the next island.', 'rod_shop':'Rod shop: equipment system not connected yet.', 'sell_fish':'Fish merchant: selling system not connected yet.'}[near['interaction']]
                    else: message = 'Move closer to a merchant or guide.'
                    expires = elapsed + 3
                elif e.key == pygame.K_f:
                    zone = next((z for z in MAP['fishing_zones'] if z['x_min'] <= x <= z['x_max']),None)
                    message = ('Regular fishing zone - fishing test is in Pack 03.' if zone and zone['kind']=='regular' else 'Legendary zone - requires completed regular index and Harbor Master Rod.' if zone else 'Walk to the pier to fish.')
                    expires = elapsed + 3
        keys = pygame.key.get_pressed()
        direction = int(keys[pygame.K_d] or keys[pygame.K_RIGHT])-int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        if direction: face = direction
        x = max(MAP['walk_bounds'][0], min(MAP['walk_bounds'][1], x + direction*85*dt))
        camera = int(max(0, min(MAP['world_size'][0]-W, x-W/2)))
        canvas.blit(img(MAP.get('sky', {}).get(sky[phase], f'assets/environments/shared/sky/{sky[phase]}.png')),(0,0))
        def props(layer):
            for p in MAP['props']:
                if p['layer'] == layer:
                    art = img(p['asset']); canvas.blit(art,(p['x']-camera,p['bottom']-art.get_height()))
        props('landscape')
        water_frame = int(elapsed*3)%3
        for tile in MAP['tiles']:
            tx = tile['x']-camera
            if not -16 < tx < W: continue
            path = tile['asset'] + (f'/{water_frame:02}.png' if tile['animated'] else '')
            canvas.blit(img(path),(tx,tile['y']))
        props('back')
        for n in MAP['npcs']:
            frame = int((elapsed%2)>1.87)
            art = img(f"assets/npcs/{n['id']}/idle/{frame:02}.png")
            canvas.blit(art,(n['x']-16-camera,n['y']-32))
        props('front')
        state = 'walk' if direction else 'idle'
        frame = int(elapsed*8)%4 if direction else int((elapsed%2)>1.87)
        art = img(f'assets/characters/{char}/{state}/{frame:02}.png')
        if face < 0: art = pygame.transform.flip(art, True, False)
        canvas.blit(art,(int(x)-16-camera,feet-32))
        props('occluder')
        if phase >= 2:
            tint = pygame.Surface((W,H),pygame.SRCALPHA)
            tint.fill((111,55,38,28) if phase==2 else (18,26,55,75)); canvas.blit(tint,(0,0))
        label('LEVEL 1 | BALARING HARBOR',8,8)
        label('A/D: walk  E: talk  F: zone  Tab: character  1-4: sky',8,H-17)
        if elapsed < expires: label(message,8,29)
        pygame.transform.scale(canvas,screen.get_size(),screen)
        pygame.display.flip()
    pygame.quit()

if __name__ == '__main__': main()
