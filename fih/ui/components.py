"""Reusable Pygame UI components for FIH. Create display before loading assets."""
from fih.core.config import ROOT as PROJECT_ROOT
import pygame

ROOT = PROJECT_ROOT / 'assets' / 'ui'
_CACHE = {}
_SLICE_CACHE = {}
_IMAGE_LOADER = None


def set_image_loader(loader=None):
    """Let the integrated game share its asset cache; previews keep local loading."""
    global _IMAGE_LOADER
    _IMAGE_LOADER = loader
    _CACHE.clear()
    _SLICE_CACHE.clear()

def image(name):
    if _IMAGE_LOADER is not None:
        return _IMAGE_LOADER('assets/ui/' + name)
    if name not in _CACHE:
        _CACHE[name] = pygame.image.load(str(ROOT / name)).convert_alpha()
    return _CACHE[name]

def nine_slice(surface, name, rect, border=4):
    """Stretch the center/edges, preserve native pixel corners."""
    rect = pygame.Rect(rect)
    if min(rect.size) <= 0:
        return
    key = (name, rect.size, border)
    if key in _SLICE_CACHE:
        surface.blit(_SLICE_CACHE[key], rect.topleft)
        return
    source = image(name)
    patch = pygame.Surface(rect.size, pygame.SRCALPHA)
    w, h = source.get_size()
    b = min(border, w//2, h//2, rect.w//2, rect.h//2)
    if b == 0:
        return
    sx = (0,b,w-b,w); sy = (0,b,h-b,h)
    dx = (0,b,rect.w-b,rect.w)
    dy = (0,b,rect.h-b,rect.h)
    for j in range(3):
        for i in range(3):
            dst = pygame.Rect(dx[i],dy[j],dx[i+1]-dx[i],dy[j+1]-dy[j])
            src = pygame.Rect(sx[i],sy[j],sx[i+1]-sx[i],sy[j+1]-sy[j])
            if min(dst.size) and min(src.size):
                tile = source.subsurface(src)
                patch.blit(pygame.transform.scale(tile,dst.size),dst)
    _SLICE_CACHE[key] = patch
    surface.blit(patch, rect.topleft)

def text(surface, label, pos, font=None, color=(52,37,31), center=False, max_width=None):
    font = font or pygame.font.Font(pygame.font.get_default_font(),11)
    label=str(label)
    if max_width is not None and font.size(label)[0]>max_width:
        while label and font.size(label+"...")[0]>max_width: label=label[:-1]
        label=label+"..." if font.size("...")[0]<=max_width else ""
    # Hard pixel edges stay crisp when the game's canvas is enlarged.
    s=font.render(label,False,color)
    r=s.get_rect(center=pos) if center else s.get_rect(topleft=pos)
    surface.blit(s,r)
    return r

def panel(surface, rect, dark=False):
    nine_slice(surface,'components/'+('dark_panel' if dark else 'panel')+'.png',rect)

def button(surface, rect, label, selected=False, disabled=False, font=None):
    rect=pygame.Rect(rect)
    style='disabled' if disabled else 'selected' if selected else 'normal'
    nine_slice(surface,'components/button_'+style+'.png',rect)
    text(surface,label,rect.center,font=font,center=True,max_width=max(1,rect.w-12))

def slot(surface, rect, selected=False):
    nine_slice(surface,'components/slot'+('_selected' if selected else '')+'.png',rect)

def progress(surface, rect, value, kind='progress'):
    """Draw a normalized 0..1 meter, e.g. line durability / maximum."""
    rect=pygame.Rect(rect)
    nine_slice(surface,'bars/empty.png',rect,border=2)
    value=max(0,min(1,value))
    fill=rect.inflate(-4,-4)
    fill.width=round(fill.width*value)
    if min(fill.size)>0:
        texture=image('bars/'+kind+'.png')
        pixel=texture.get_at((texture.get_width()//2,texture.get_height()//2))
        pygame.draw.rect(surface,pixel,fill)
