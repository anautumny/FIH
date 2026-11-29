"""Standalone encounter preview. Run with pygame installed; no other packs required."""
from pathlib import Path
import json
import pygame as pg
from boss_rules import Encounter, geometry
from vertical_ui import VerticalPanel
ROOT=Path(__file__).resolve().parent
DATA=json.loads((ROOT/'data/bosses.json').read_text()); M=json.loads((ROOT/'boss_manifest.json').read_text())
pg.init(); screen=pg.display.set_mode((960,540)); pg.display.set_caption('FIH | Legendary encounter preview'); canvas=pg.Surface((480,270)); clock=pg.time.Clock(); font=pg.font.Font(None,14); big=pg.font.Font(None,21)
cache={}
panel=VerticalPanel()
fish_data={f['id']:f for f in json.loads((ROOT/'data/fish.json').read_text())}
def img(path):
    if path not in cache: cache[path]=pg.image.load(str(ROOT/path)).convert_alpha()
    return cache[path]
def txt(text,x,y,color='#f5e6cc',large=False): canvas.blit((big if large else font).render(str(text),True,color),(x,y))
def bar(x,y,value,color):
    pg.draw.rect(canvas,'#584d47',(x,y,160,10));pg.draw.rect(canvas,color,(x+1,y+1,round(158*value/100),8));pg.draw.rect(canvas,'#b99774',(x,y,160,10),1)
def center_asset(path,x,y):
    s=img(path);canvas.blit(s,s.get_rect(center=(round(x),round(y))))
index=0;e=Encounter(DATA[index]);running=True
while running:
    dt=min(.05,clock.tick(60)/1000)
    for event in pg.event.get():
        if event.type==pg.QUIT:running=False
        if event.type==pg.KEYDOWN:
            if event.key==pg.K_ESCAPE:running=False
            if pg.K_1<=event.key<=pg.K_6:index=event.key-pg.K_1;e=Encounter(DATA[index])
            if event.key==pg.K_r:e=Encounter(DATA[index])
    k=pg.key.get_pressed();mx=int(k[pg.K_RIGHT] or k[pg.K_d])-int(k[pg.K_LEFT] or k[pg.K_a]);my=int(k[pg.K_DOWN] or k[pg.K_s])-int(k[pg.K_UP] or k[pg.K_w]);e.tick(dt,mx,my,k[pg.K_SPACE])
    canvas.fill('#203442');txt(e.boss['name'],12,8,large=True);txt(f'PHASE {e.phase}',310,10)
    txt('Fish resistance',12,32);bar(12,44,e.resistance,'#ad79d4');txt('Line durability',308,32);bar(308,44,e.line,'#efb94e')
    phase=e.boss['phases'][e.phase-1];state='captured' if e.state=='captured' else 'attack' if e.state=='attack' else 'idle';frames=phase['animations'][state];center_asset(frames[int(pg.time.get_ticks()/150)%len(frames)],240,70)
    ax,ay=22,118;canvas.blit(img(M['shared']['arena']),(20,116));
    if e.state=='attack':
        for kind,p in geometry(e.pattern,e.elapsed,e.round,e.phase):
            if kind in ('safe','warn_rect','spike_rect','charge_rect'):
                x,y,w,h=p;rect=pg.Rect(ax+x,ay+y,w,h);pg.draw.rect(canvas,{'safe':'#74966d','warn_rect':'#ad8066','spike_rect':'#bc6b50','charge_rect':'#bc6b50'}[kind],rect,2 if kind in ('safe','warn_rect') else 0)
                if kind=='spike_rect':center_asset(DATA[1]['projectiles']['coral_spike'],rect.centerx,rect.centery)
                if kind=='charge_rect':center_asset(DATA[4]['projectiles']['shark_shadow'],rect.centerx,rect.centery)
            elif kind in ('drop','orb','wave'):
                x,y=p;path={'drop':DATA[0]['projectiles']['water_drop'],'orb':DATA[5]['projectiles']['abyss_orb'],'wave':DATA[5]['projectiles']['abyss_wave']}[kind];center_asset(path,ax+x,ay+y)
            elif kind in ('ring','pulse_warn'):
                x,y,r=p;pg.draw.circle(canvas,'#c5b9e2' if kind=='ring' else '#777da5',(int(ax+x),int(ay+y)),int(r),2)
            elif kind in ('stop','move','warn_stop','warn_move'):
                stop=kind.endswith('stop');c='#639acf' if stop else '#efb94e';pg.draw.rect(canvas,c,(ax,ay,436,108),3);center_asset(DATA[3]['projectiles']['blue_electricity' if stop else 'orange_electricity'],ax+20,ay+20);txt(('WARNING: ' if kind.startswith('warn') else '')+('STOP' if stop else 'MOVE'),ax+35,ay+10,c,True)
        if e.invulnerable<=0 or int(e.invulnerable*12)%2: center_asset(M['shared']['hook'],ax+e.x,ay+e.y)
        txt(e.boss['instruction'],12,236)
    elif e.state=='reel':
        # Place the vertical panel to the right, clear of instructions and HUD.
        panel.draw(canvas,e.reeling,img(fish_data[e.boss['id']]['sprite']),position=(394,78))
        txt('REEL! Follow the fish.',100,153,large=True)
        txt('Hold SPACE to rise; release to fall.',100,176)
        txt('Fill the meter to reduce resistance.',100,194)

    else:
        title={'escaped':'FISH ESCAPED','captured':'FISH CAPTURED'}[e.state];txt(title,175,150,large=True);txt('Choose another preview (1-6); R: reset preview.',125,180)
    txt('1-6: boss   WASD / arrows: hook   Hold SPACE: rise   R: reset preview   ESC: quit',12,255)
    screen.blit(pg.transform.scale(canvas,screen.get_size()),(0,0));pg.display.flip()
pg.quit()
