"""Standalone UI gallery + interactive navigation demo; no gameplay integration."""
from pathlib import Path
import json
import pygame
from ui_components import panel,button,text,progress
from ui_navigation import REGIONS,MENU,move_selection,can_enter
ROOT=Path(__file__).resolve().parent

def main():
    pygame.init()
    window=pygame.display.set_mode((960,540)); pygame.display.set_caption('FIH - UI preview')
    native=pygame.Surface((480,270)); clock=pygame.time.Clock()
    manifest=json.loads((ROOT/'ui_manifest.json').read_text())
    screens=[pygame.image.load(str(ROOT/s['preview'])).convert() for s in manifest['screens']]
    font=pygame.font.Font(None,16); title=pygame.font.Font(None,24)
    index=0; mode='gallery'; menu=0; region=0; unlocked=2; message=''; running=True
    while running:
        for e in pygame.event.get():
            if e.type==pygame.QUIT: running=False
            if e.type!=pygame.KEYDOWN: continue
            if e.key==pygame.K_TAB:
                mode='menu' if mode=='gallery' else 'gallery'; message=''; continue
            if mode=='gallery':
                if e.key in (pygame.K_RIGHT,pygame.K_DOWN,pygame.K_PAGEDOWN): index=move_selection(index,1,len(screens))
                elif e.key in (pygame.K_LEFT,pygame.K_UP,pygame.K_PAGEUP): index=move_selection(index,-1,len(screens))
                elif e.key==pygame.K_HOME: index=0
                elif e.key==pygame.K_END: index=len(screens)-1
                elif e.key==pygame.K_ESCAPE: running=False
            elif mode=='menu':
                if e.key==pygame.K_UP: menu=move_selection(menu,-1,len(MENU))
                elif e.key==pygame.K_DOWN: menu=move_selection(menu,1,len(MENU))
                elif e.key==pygame.K_RETURN:
                    if menu==0: mode='gallery'; index=1
                    elif menu==1: mode='chart'
                    else: running=False
                elif e.key==pygame.K_ESCAPE: mode='gallery'
            else:
                if e.key in (pygame.K_LEFT,pygame.K_UP): region=move_selection(region,-1,len(REGIONS)); message=''
                elif e.key in (pygame.K_RIGHT,pygame.K_DOWN): region=move_selection(region,1,len(REGIONS)); message=''
                elif e.key==pygame.K_RETURN: message=('Would enter '+REGIONS[region]) if can_enter(region,unlocked) else 'Locked: complete the previous region.'
                elif e.key==pygame.K_ESCAPE: mode='menu'; message=''
        if mode=='gallery':
            native.blit(screens[index],(0,0))
            pygame.display.set_caption(f'FIH UI gallery {index+1}/{len(screens)} | Arrows: browse | Tab: navigation demo')
        elif mode=='menu':
            native.fill((172,203,213)); panel(native,(128,20,224,230))
            text(native,'F I H',(240,46),title,center=True); text(native,'Fish / Index / Hunt',(240,70),font,center=True)
            for i,name in enumerate(MENU): button(native,(158,90+i*39,164,28),name,selected=i==menu,font=font)
            text(native,'Arrows / Enter / Tab gallery',(240,225),font,center=True)
        else:
            native.fill((54,95,120)); panel(native,(12,10,456,250))
            text(native,'Sea Chart - navigation demo',(240,29),title,center=True)
            for i,name in enumerate(REGIONS):
                button(native,(26+(i%2)*218,54+(i//2)*44,210,34),name+(' [locked]' if not can_enter(i,unlocked) else ''),selected=i==region,disabled=not can_enter(i,unlocked),font=font)
                if i==region: pygame.draw.rect(native,(239,185,78),(24+(i%2)*218,52+(i//2)*44,214,38),1)
            text(native,message or 'Select an island. First two are open in this demo.',(240,204),font,center=True)
            progress(native,(80,219,320,10),unlocked/6)
            text(native,'Arrows / Enter / Esc back / Tab gallery',(240,245),font,center=True)
        window.blit(pygame.transform.scale(native,window.get_size()),(0,0)); pygame.display.flip();clock.tick(60)
    pygame.quit()
if __name__=='__main__':main()
