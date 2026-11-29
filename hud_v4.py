"""Reusable gameplay HUD and inventory preview; pass real game state on integration."""
import pygame as pg
from ui_components import panel,slot,text,image,button

def draw_hud(surface,region,level,discovered,total,day,time,gold,items,selected=0):
    w,h=surface.get_size(); f=pg.font.Font(None,15); small=pg.font.Font(None,13); title=pg.font.Font(None,18)
    panel(surface,(7,7,152,34)); text(surface,region,(14,12),title,max_width=138); text(surface,f'Level {level}  |  Index {discovered}/{total}',(14,27),small,max_width=138)
    panel(surface,(w-135,7,128,34)); surface.blit(pg.transform.scale(image('icons/sun.png'),(12,12)),(w-129,12));text(surface,f'Day {day}  {time}',(w-112,12),f,max_width=98)
    surface.blit(pg.transform.scale(image('icons/coin.png'),(10,10)),(w-128,27));text(surface,f'{gold:,} G',(w-112,27),small,max_width=98)
    # Items are (surface, count), with no bait entries; callers filter bait out.
    x=(w-210)//2; y=h-52; panel(surface,(x,y,210,30),dark=True)
    for i in range(7):
        sx=x+4+i*29;slot(surface,(sx,y+3,27,24),i==selected);text(surface,str(i+1),(sx+3,y+4),small)
        if i<len(items):
            sprite,count=items[i]; ratio=min(19/sprite.get_width(),15/sprite.get_height()); sprite=pg.transform.scale(sprite,(max(1,round(sprite.get_width()*ratio)),max(1,round(sprite.get_height()*ratio)))); surface.blit(sprite,sprite.get_rect(center=(sx+13,y+17)))
            if count>1:text(surface,str(count),(sx+25-small.size(str(count))[0],y+4),small)
    button(surface,(w//2-62,h-20,124,16),'I - Open Inventory',font=small)

def draw_inventory(surface,items):
    panel(surface,(48,30,384,210)); f=pg.font.Font(None,17); text(surface,'Inventory',(240,47),f,center=True)
    for i in range(24):
        x=68+i%8*43;y=67+i//8*43;slot(surface,(x,y,39,39),i==0)
        if i<len(items):
            sprite,count=items[i]; ratio=min(28/sprite.get_width(),24/sprite.get_height()); sprite=pg.transform.scale(sprite,(max(1,round(sprite.get_width()*ratio)),max(1,round(sprite.get_height()*ratio))));surface.blit(sprite,sprite.get_rect(center=(x+19,y+19)))
            if count>1:text(surface,str(count),(x+28,y+27),f)
    text(surface,'I or Esc - Close inventory',(240,220),f,center=True)
