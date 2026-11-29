"""Walkable map preview for FIH. Extract packs 01-10 into the same root first.
This preview does not implement the actual fishing, shop, or unlock gameplay."""
from pathlib import Path
import json
import pygame
ROOT = Path(__file__).resolve().parent
LEVELS = json.loads((ROOT/'data/levels.json').read_text())
W,H=480,270
PHASES=('morning','afternoon','sunset','night')

def main():
    pygame.init()
    screen=pygame.display.set_mode((W*3,H*3)); canvas=pygame.Surface((W,H)).convert()
    clock=pygame.time.Clock(); font=pygame.font.Font(None,14); cache={}
    def img(path):
        if path not in cache: cache[path]=pygame.image.load(str(ROOT/path)).convert_alpha()
        return cache[path]
    def load(index):
        m=json.loads((ROOT/LEVELS[index]['map']).read_text())
        return m,float(m['spawn'][0]),PHASES.index(m.get('default_phase','morning'))
    def label(text,x,y):
        s=font.render(text,False,(245,230,204)); pygame.draw.rect(canvas,(69,51,46),(x-2,y-2,s.get_width()+4,s.get_height()+4)); canvas.blit(s,(x,y))
    idx=0;m,x,phase=load(idx); char='boy'; face=1; elapsed=0.; expires=0.; message=''; running=True
    while running:
        dt=min(clock.tick(60)/1000,.1);elapsed+=dt
        for e in pygame.event.get():
            if e.type==pygame.QUIT:running=False
            if e.type!=pygame.KEYDOWN:continue
            if e.key==pygame.K_ESCAPE:running=False
            elif pygame.K_1<=e.key<=pygame.K_6:
                idx=e.key-pygame.K_1;m,x,phase=load(idx);message='';expires=0
            elif e.key==pygame.K_t:phase=(phase+1)%4
            elif e.key==pygame.K_TAB:char='girl' if char=='boy' else 'boy'
            elif e.key==pygame.K_e:
                near=min(m['npcs'],key=lambda n:abs(x-n['x']),default=None)
                message=('Interaction: '+near['interaction']+' (preview only)') if near and abs(x-near['x'])<=28 else 'No nearby NPC.';expires=elapsed+4
            elif e.key==pygame.K_f:
                zone=next((z for z in m['fishing_zones'] if z['x_min']<=x<=z['x_max']),None)
                message=('Zone: '+zone['id']+(' - boss requirements apply' if zone['kind']=='legendary' else ' - regular fishing')) if zone else 'Walk to a fishing zone.';expires=elapsed+4
        keys=pygame.key.get_pressed();direction=int(keys[pygame.K_d] or keys[pygame.K_RIGHT])-int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        if direction:face=direction
        x=max(m['walk_bounds'][0],min(m['walk_bounds'][1],x+direction*85*dt)); camera=int(max(0,min(m['world_size'][0]-W,x-W/2)))
        sky=m.get('sky',{}).get(PHASES[phase],f'assets/environments/shared/sky/{PHASES[phase]}.png');canvas.blit(img(sky),(0,0))
        for p in m['props']:
            if p['layer']=='landscape':
                a=img(p['asset']);canvas.blit(a,(p['x']-camera,p['bottom']-a.get_height()))
        waterframe=int(elapsed*3)%3
        for t in m['tiles']:
            tx=t['x']-camera
            if -16<tx<W: canvas.blit(img(t['asset']+(f'/{waterframe:02}.png' if t['animated'] else '')),(tx,t['y']))
        for layer in ('back','front'):
            for p in m['props']:
                if p['layer']==layer:
                    a=img(p['asset']);canvas.blit(a,(p['x']-camera,p['bottom']-a.get_height()))
            if layer=='back':
                for n in m['npcs']:
                    a=img(f"assets/npcs/{n['id']}/idle/{int(elapsed%2>1.87):02}.png");canvas.blit(a,(n['x']-16-camera,n['y']-32))
        if idx<5:
            state='walk' if direction else 'idle';frame=int(elapsed*8)%4 if direction else int(elapsed%2>1.87);a=img(f'assets/characters/{char}/{state}/{frame:02}.png')
            if face<0:a=pygame.transform.flip(a,True,False)
            canvas.blit(a,(int(x)-16-camera,m['ground_y']-32))
        for p in m['props']:
            if p['layer']=='occluder':
                a=img(p['asset']);canvas.blit(a,(p['x']-camera,p['bottom']-a.get_height()))
        if phase in (2,3) and idx<5:
            tint=pygame.Surface((W,H),pygame.SRCALPHA);tint.fill((111,55,38,22) if phase==2 else (18,26,55,55));canvas.blit(tint,(0,0))
        label(m['name'].upper(),8,8);label(PHASES[phase].upper(),400,8)
        if idx==5:label('Final encounter backdrop - combat preview: preview_bosses.py',8,31)
        elif elapsed<expires:label(message,8,31)
        label('1-6 Region  A/D Walk  T Time  E Talk  F Spot  Tab Character',8,H-16)
        pygame.display.set_caption('FIH | '+m['name']+' | asset preview');pygame.transform.scale(canvas,screen.get_size(),screen);pygame.display.flip()
    pygame.quit()
if __name__=='__main__':main()
