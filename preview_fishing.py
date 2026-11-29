"""FIH 03: standalone fishing asset and vertical reeling demo (Python + Pygame)."""
import json
import random
from pathlib import Path
import pygame
from vertical_reeling import Reeling
from vertical_ui import VerticalPanel
from hud_v4 import draw_hud, draw_inventory
from ui_components import panel as ui_panel, text as ui_text
from fishing_rules import bite_wait_seconds
ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets' / 'fishing'
SIZE = (480, 270)

def main():
    pygame.init()
    screen = pygame.display.set_mode((1440, 810))
    pygame.display.set_caption('FIH | Fishing animation test')
    canvas = pygame.Surface(SIZE).convert()
    font = pygame.font.Font(None, 16)
    clock = pygame.time.Clock()
    manifest = json.loads((ROOT / 'fishing_manifest.json').read_text())
    cache = {str(p.relative_to(ASSETS)).replace('\\', '/'): pygame.image.load(str(p)).convert_alpha() for p in ASSETS.rglob('*.png')}
    rarity_names = list(manifest['rarity_colors'])
    fishes = json.loads((ROOT/'data/fish.json').read_text())
    rods = json.loads((ROOT/'data/rods.json').read_text())
    rod = rods[0]
    panel = VerticalPanel()
    reel = None
    fish_image = None
    facing = 1
    who, rarity, state = 'boy', 'common', 'ready'
    timer, delay = 0, 2.5
    running = True
    inventory_open = False
    sample_fish = [fishes[i] for i in (0,2,3)]
    sample_items = [(pygame.image.load(str(ROOT/f["sprite"])).convert_alpha(),q) for f,q in zip(sample_fish,(4,2,1))]
    level=json.loads((ROOT/"data/level_01_balaring_harbor.json").read_text())
    camera=480
    pos=(146,level["ground_y"]-48)
    world_cache={}
    def world_image(path):
        if path not in world_cache:world_cache[path]=pygame.image.load(str(ROOT/path)).convert_alpha()
        return world_cache[path]
    bob = (379, 192)
    def blit(key, xy):
        canvas.blit(cache[key], xy)
    def label(text, xy, color='#45332e'):
        canvas.blit(font.render(text, False, color), xy)
    while running:
        dt = min(clock.tick(60) / 1000, .1)
        timer += dt
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if inventory_open:
                    if e.key in (pygame.K_i,pygame.K_ESCAPE): inventory_open=False
                    continue
                if e.key == pygame.K_i and state == "ready":
                    inventory_open=True
                elif e.key == pygame.K_ESCAPE:
                    running = False
                elif e.key in (pygame.K_1, pygame.K_2):
                    who = 'boy' if e.key == pygame.K_1 else 'girl'
                elif pygame.K_3 <= e.key <= pygame.K_7 and state == 'ready':
                    rarity = rarity_names[e.key - pygame.K_3]
                elif e.key == pygame.K_r:
                    state, timer = 'ready', 0
                elif e.key == pygame.K_f and state == 'ready':
                    state, timer = 'casting', 0
                    delay = bite_wait_seconds(rod)
                elif e.key == pygame.K_TAB and state == 'ready':
                    rod = rods[(rods.index(rod)+1)%len(rods)]
                elif e.key in (pygame.K_LEFT, pygame.K_RIGHT) and state == 'ready':
                    facing = -1 if e.key == pygame.K_LEFT else 1
                elif e.key == pygame.K_SPACE and state == 'bite':
                    # This is a forced-rarity test; full game uses roll_bite and KG checks.
                    candidates = [f for f in fishes if f['rarity']==rarity]
                    fish = candidates[0]
                    reel = Reeling(rod, fish)
                    fish_image = pygame.image.load(str(ROOT/fish['sprite'])).convert_alpha()
                    state, timer = 'reeling', 0
        if inventory_open: timer -= dt
        if state == 'reeling':
            result = reel.tick(dt, pygame.key.get_pressed()[pygame.K_SPACE])
            if result != 'active':
                state, timer = ('catch_success' if result=='caught' else 'catch_failed'), 0
        if state == 'casting' and timer >= 3 / 8:
            state, timer = 'waiting', 0
        elif state == 'waiting' and timer >= delay:
            state, timer = 'bite', 0
        elif state == 'bite' and timer >= 3:
            state, timer = 'catch_failed', 0
        elif state in ('catch_success', 'catch_failed') and timer >= 1.5:
            state, timer = 'ready', 0
        canvas.blit(world_image(level['sky']['morning']),(0,0))
        for p in level['props']:
            if p['layer']=='landscape':
                a=world_image(p['asset']);canvas.blit(a,(p['x']-camera,p['bottom']-a.get_height()))
        for t in level['tiles']:
            tx=t['x']-camera
            if -16<tx<480:
                path=t['asset']+(f'/{int(pygame.time.get_ticks()/330)%3:02}.png' if t['animated'] else '')
                canvas.blit(world_image(path),(tx,t['y']))
        for layer in ('back','front'):
            for p in level['props']:
                if p['layer']==layer:
                    a=world_image(p['asset']);canvas.blit(a,(p['x']-camera,p['bottom']-a.get_height()))
            if layer=='back':
                for n in level['npcs']:
                    a=world_image(f"assets/npcs/{n['id']}/idle/00.png");canvas.blit(a,(n['x']-16-camera,n['y']-32))
        pose = 'waiting' if state in ('ready', 'bite') else state
        a = manifest['animations'][f'{who}/{pose}']
        index = int(timer * a['fps'])
        index = index % len(a['frames']) if a['loop'] else min(index, len(a['frames']) - 1)
        f = a['frames'][index]
        image = cache[f'{who}/{pose}/{f["frame"]}']
        canvas.blit(image if facing==1 else pygame.transform.flip(image,True,False),pos)
        def anchor(pt): return (pos[0]+(pt[0] if facing==1 else 47-pt[0]),pos[1]+pt[1])
        h, tip = anchor(f['hand']), anchor(f['rod_tip'])
        bob = (290,198) if facing==1 else (98,198)
        pygame.draw.line(canvas, '#45332e', h, tip, 3)
        pygame.draw.line(canvas, '#b77b51', h, tip, 1)
        if state in ('waiting', 'bite', 'reeling'):
            pygame.draw.line(canvas, '#f5e6cc', tip, bob, 1)
            if state == 'waiting' and timer < .3:
                bstate, j = 'splash', min(2, int(timer * 10))
                blit(f'effects/water_splash/{j:02}.png', (bob[0]-12, bob[1]-10))
            else:
                bstate = 'bite' if state == 'bite' else 'idle'
                j = int(timer * (8 if bstate == 'bite' else 3)) % 2
            blit(f'bobber/{bstate}/{j:02}.png', (bob[0]-8, bob[1]-7))
        for p in level['props']:
            if p['layer']=='occluder':
                a=world_image(p['asset']);canvas.blit(a,(p['x']-camera,p['bottom']-a.get_height()))
        if state == 'bite':
            blit(f'alerts/{rarity}.png', (pos[0]+18, pos[1]-5))
        if state == 'reeling':
            panel.draw(canvas,reel,fish_image,(pos[0],pos[1],48,48),facing)
        rod_image=world_image(rod['sprite'])
        items=[(rod_image,1)]+sample_items
        draw_hud(canvas,'Balaring Harbor',1,3,6,1,'08:40',425,items)
        messages={'ready':'F: Cast  |  Tab: Rod  |  1-2: Angler','casting':'Casting...','waiting':'Waiting for a bite','bite':'Space: Hook the fish','reeling':'Hold Space to rise / Release to fall','catch_success':'Fish caught!','catch_failed':'Fish escaped!'}
        ui_panel(canvas,(142,47,196,17));ui_text(canvas,messages[state],(240,55),pygame.font.Font(None,13),center=True,max_width=188)
        if inventory_open:draw_inventory(canvas,items)
        pygame.transform.scale(canvas, screen.get_size(), screen)
        pygame.display.flip()
    pygame.quit()

if __name__ == '__main__':
    main()
