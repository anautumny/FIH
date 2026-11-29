"""Cached pixel UI symbols; original sun/moon/bag art plus tiny weather glyphs."""
import pygame


class StatusIcons:
    def __init__(self, assets):
        self.sun = assets.image('assets/ui/icons/sun.png', (16, 16))
        self.moon = assets.image('assets/ui/icons/moon.png', (16, 16))
        self.bag = assets.image('assets/ui/icons/backpack.png', (16, 16))
        snowflake = pygame.Surface((8, 8), pygame.SRCALPHA)
        for a, b in (((3, 0), (3, 7)), ((0, 3), (7, 3)), ((1, 1), (6, 6)), ((1, 6), (6, 1))):
            pygame.draw.line(snowflake, (106, 165, 190), a, b)
        self.seasons = {
            'spring': assets.fitted('assets/environments/shared/decorations/vegetation/flowers.png', (16, 16)),
            'summer': assets.fitted('assets/environments/shared/decorations/vegetation/palm.png',(16,16)),
            'autumn': assets.fitted('assets/environments/shared/decorations/vegetation/tree_autumn.png', (16, 16)),
            'winter': pygame.transform.scale(snowflake, (16, 16)),
        }
        clear=pygame.Surface((16,16),pygame.SRCALPHA)
        # Clear-air sparkles and a horizon: no sun/moon duplicated from time.
        for x,y,r in ((5,5,3),(12,4,1),(10,10,2)):
            pygame.draw.line(clear,(52,37,31),(x-r-1,y),(x+r+1,y),3)
            pygame.draw.line(clear,(52,37,31),(x,y-r-1),(x,y+r+1),3)
            pygame.draw.line(clear,(237,212,146),(x-r,y),(x+r,y))
            pygame.draw.line(clear,(237,212,146),(x,y-r),(x,y+r))
        pygame.draw.line(clear,(110,163,184),(2,14),(13,14))
        self.weather = {'clear': clear}
        for name in ('cloudy', 'drizzle', 'storm', 'thunder', 'fog'):
            image = pygame.Surface((16, 16), pygame.SRCALPHA)
            if name == 'fog':
                for rect in ((2, 3, 11, 2), (4, 7, 10, 2), (1, 11, 12, 2)):
                    pygame.draw.rect(image, (52, 37, 31), pygame.Rect(rect).inflate(2, 2))
                    pygame.draw.rect(image, (193, 204, 200), rect)
            else:
                for rect in ((5, 3, 6, 5), (2, 6, 12, 5), (9, 5, 5, 5)):
                    pygame.draw.rect(image, (52, 37, 31), pygame.Rect(rect).inflate(2, 2))
                for rect in ((5, 3, 6, 5), (2, 6, 12, 5), (9, 5, 5, 5)):
                    pygame.draw.rect(image, (137, 158, 169) if name in ('storm', 'thunder') else (225, 218, 197), rect)
                if name in ('drizzle', 'storm'):
                    for x in (4, 8, 12): pygame.draw.line(image, (92, 146, 170), (x, 12), (x - 1, 14))
                if name == 'storm':
                    pygame.draw.line(image, (213, 218, 204), (0, 13), (6, 11))
                if name == 'thunder':
                    pygame.draw.polygon(image, (52, 37, 31), ((8, 8), (13, 8), (10, 11), (12, 11), (6, 16), (7, 12), (5, 12)))
                    pygame.draw.polygon(image, (244, 193, 86), ((9, 9), (11, 9), (8, 12), (10, 12), (7, 14), (8, 11), (7, 11)))
            self.weather[name] = image
