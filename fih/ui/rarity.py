"""Shared native UI accents; rarity never changes source fish artwork."""
import pygame

COLORS = {
    'common': (245,241,231),
    'uncommon': (131,198,106),
    'rare': (88,168,223),
    'epic': (173,121,212),
    'legendary': (239,185,78),
    'secret': (224,149,206),
    'trash': (147,158,169),
}


def rarity_color(rarity):
    return COLORS.get(str(rarity).lower(),COLORS['common'])


def rarity_strip(surface,rect,rarity):
    """Small backed swatch, below the sprite and away from favorite stars."""
    rect=pygame.Rect(rect)
    mark=pygame.Rect(rect.left+4,rect.bottom-4,rect.width-8,2)
    pygame.draw.rect(surface,(69,51,46),mark.inflate(2,2))
    pygame.draw.rect(surface,rarity_color(rarity),mark)
    return mark


def tint_alert(source,rarity):
    """Retain existing alert shape, dark outline, white glint and hard alpha."""
    result=source.copy()
    for x in range(result.get_width()):
        for y in range(result.get_height()):
            color=result.get_at((x,y))
            if color.a and tuple(color[:3]) not in ((69,51,46),(255,255,255)):
                result.set_at((x,y),(*rarity_color(rarity),color.a))
    return result
