"""Calm native menu scenery following the computer's local real-life hour."""
from datetime import datetime
import pygame


class MenuBackground:
    def __init__(self, assets):
        water = assets.animation('assets/environments/shared/water/deep')
        self.frames = {}
        for phase in ('morning','afternoon','sunset','night'):
            sky = assets.image(f'assets/environments/shared/sky/{phase}.png')
            self.frames[phase] = self.make_frames(sky,water,phase)

    @staticmethod
    def phase_for_hour(hour):
        if 6<=hour<12:return 'morning'
        if 12<=hour<17:return 'afternoon'
        if 17<=hour<19:return 'sunset'
        return 'night'

    def make_frames(self,sky,water,phase):
        frames=[]
        shade = pygame.Surface((480, 270), pygame.SRCALPHA)
        shade.fill((8,16,25,110 if phase=='night' else 145))
        for index, tile in enumerate(water):
            frame = sky.copy()
            for y in range(198, 270, tile.get_height()):
                for x in range(0, 480, tile.get_width()):
                    frame.blit(tile, (x, y))
            for row, width in enumerate((18, 26, 34, 22, 30)):
                x = 377 - width // 2 + (index - 1) * 2
                pygame.draw.line(frame, (111, 140, 147), (x, 206 + row * 10), (x + width, 206 + row * 10))
            frame.blit(shade, (0, 0))
            frames.append(frame)
        return frames

    def draw(self, surface, elapsed=0, *, hour=None):
        hour=datetime.now().hour if hour is None else hour
        frames=self.frames[self.phase_for_hour(hour)]
        surface.blit(frames[int(elapsed * .7) % len(frames)], (0, 0))
