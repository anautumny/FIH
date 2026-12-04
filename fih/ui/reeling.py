"""Tall, slim fishing meter with cached markers and a separate progress rail."""
from fih.core.config import ROOT
import pygame as pg
from fih.fishing.reeling import TRACK_HEIGHT, panel_position, net_progress_speed
from fih.ui.rarity import rarity_color, tint_alert
DIR=ROOT/'assets/fishing/minigame'
CORE_SIZE=(30,168)
LABEL_GUTTER=12
PANEL_SIZE=(CORE_SIZE[0]+LABEL_GUTTER,CORE_SIZE[1])
DISPLAY_TRACK=144
TRACK_WIDTH=14
class VerticalPanel:
    def __init__(self, assets=None):
        self.images={p.stem:(assets.image(p.relative_to(ROOT)) if assets else pg.image.load(str(p)).convert_alpha()) for p in DIR.glob('*.png')}
        self.font=assets.font(8) if assets else pg.font.Font(pg.font.get_default_font(),8)
        ready_font = self.font
        self.ready_label = ready_font.render('Ready', False, '#34251f')
        self.zones = {}
        self.fish_icons = {}
        self.percentages = {}
        self.penalty_font = assets.font(8) if assets else pg.font.Font(pg.font.get_default_font(), 8)
        self.penalty_labels = {}
        # Existing neutral marker: the hooked species is revealed only on land.
        mask = pg.mask.from_surface(self.images['indicator'])
        self.marker = mask.to_surface(setcolor='#45332e', unsetcolor=(0,0,0,0))
        self.secret_markers = self.make_secret_markers()
        self.boss_markers = self.make_boss_markers()
        self.marker = pg.transform.scale(self.marker, (TRACK_WIDTH, 9))
        self.secret_markers = tuple(pg.transform.scale(frame, (TRACK_WIDTH, 9)) for frame in self.secret_markers)
        self.boss_markers = tuple(pg.transform.scale(frame, (TRACK_WIDTH, 9)) for frame in self.boss_markers)
        self.secret_alerts = self.make_secret_alerts()
        self.alerts={}
        for rarity in ('common','uncommon','rare','epic','legendary','trash'):
            path=ROOT/'assets/fishing/alerts'/f"{'common' if rarity=='trash' else rarity}.png"
            source=assets.image(path.relative_to(ROOT)) if assets else pg.image.load(str(path)).convert_alpha()
            self.alerts[rarity]=tint_alert(source,rarity)

    def make_secret_markers(self):
        frames = []
        mask = pg.mask.from_surface(self.marker)
        for phase in range(8):
            frame = pg.Surface((22, 14), pg.SRCALPHA)
            color = (rarity_color('secret'), '#e7d9ef', '#b89ed1', '#e7d9ef')[phase // 2]
            silhouette = mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))
            frame.blit(silhouette, silhouette.get_rect(center=(11, 7)))
            for index in range(3):
                x = (phase * 2 + index * 7) % 22
                y = 1 if (index + phase // 2) % 2 else 12
                pg.draw.rect(frame, '#efd9a8' if index == phase % 3 else '#9681b5', (x, y, 1, 1))
            frames.append(frame)
        return tuple(frames)

    def make_boss_markers(self):
        frames=[]
        for phase in range(4):
            frame=pg.Surface((22,14),pg.SRCALPHA)
            # An anonymous sharp-finned silhouette, never the boss's own art.
            pg.draw.polygon(frame,'#45332e',((2,5),(6,7),(2,10),(3,3),(7,5),
                (10,4),(12,1),(15,4),(19,5),(21,8),(18,11),(14,11),(12,13),(10,10),(7,10)))
            pg.draw.line(frame,('#bc6b50','#d7a086')[phase//2],(9,6),(17,6))
            pg.draw.rect(frame,'#e7d9cf',(18,7,1,1))
            frames.append(frame)
        return tuple(frames)

    @staticmethod
    def make_secret_alerts():
        frames = []
        for phase in range(8):
            frame = pg.Surface((22, 24), pg.SRCALPHA)
            pg.draw.polygon(frame, '#34251f', ((11,0),(16,5),(14,15),(8,15),(6,5)))
            pg.draw.polygon(frame, rarity_color('secret'), ((11,2),(14,5),(12,13),(10,13),(8,5)))
            pg.draw.rect(frame, '#34251f', (8,17,6,6))
            pg.draw.rect(frame, '#efd9a8', (10,19,2,2))
            for x, y, active in ((2,7,phase<4),(19,14,phase>=4)):
                color = '#efd9a8' if active else '#9681b5'
                pg.draw.line(frame, color, (x-1,y),(x+1,y))
                pg.draw.line(frame, color, (x,y-1),(x,y+1))
            frames.append(frame)
        return tuple(frames)

    def secret_alert(self, elapsed):
        return self.secret_alerts[int(elapsed * 8) % len(self.secret_alerts)]

    def penalty_label(self, reel):
        penalty = -net_progress_speed(getattr(reel, 'fish', {}), getattr(reel, 'rod', None))
        if penalty == 0:
            return None
        if penalty not in self.penalty_labels:
            label = f'{-penalty:+g}% progress speed'
            ink = self.penalty_font.render(label, False, '#1a1512')
            lettering = self.penalty_font.render(label, False, '#f5e6cc')
            outlined = pg.Surface((ink.get_width() + 2, ink.get_height() + 2), pg.SRCALPHA)
            for dx, dy in ((0,0),(1,0),(2,0),(0,1),(2,1),(0,2),(1,2),(2,2)):
                outlined.blit(ink, (dx, dy))
            outlined.blit(lettering, (1, 1))
            self.penalty_labels[penalty] = pg.transform.rotate(outlined, 90)
        return self.penalty_labels[penalty]

    def draw(self,surface,reel,fish_image=None,player_rect=None,facing=1,position=None):
        rarity=getattr(reel,'fish',{}).get('rarity')
        secret=rarity=='secret'
        boss=rarity=='legendary'
        edge,trim,paper,track_color,grid,progress=(
            ('#493d5b','#a78abc','#e7d9ef','#9a91a7','#898094','#9d80b3') if secret else
            ('#342d34','#a47868','#ddd1c0','#9b9997','#838382','#a36e5d') if boss else
            ('#34251f','#e4bf88','#f5e6cc','#b7b09f','#a29d8d','#74966d'))
        label = self.penalty_label(reel)
        size = PANEL_SIZE if label is not None else CORE_SIZE
        x,y=position if position is not None else panel_position(player_rect,facing,surface.get_size(),size)[:2]
        x=max(0,min(surface.get_width()-size[0],x))
        y=max(min(44, surface.get_height()-size[1]),min(surface.get_height()-size[1],y))
        bounds = pg.Rect(x, y, *size)
        label_left = player_rect is not None and position is None and bounds.centerx < pg.Rect(player_rect).centerx
        if label is not None:
            surface.blit(label, label.get_rect(center=(x + (6 if label_left else CORE_SIZE[0]+6), y + CORE_SIZE[1]//2)))
            if label_left: x += LABEL_GUTTER
        top=y+17; scale=DISPLAY_TRACK/TRACK_HEIGHT
        pg.draw.rect(surface, edge, (x,y,*CORE_SIZE))
        pg.draw.rect(surface, trim, (x+1,y+1,CORE_SIZE[0]-2,CORE_SIZE[1]-2))
        pg.draw.rect(surface, paper, (x+3,y+3,CORE_SIZE[0]-6,CORE_SIZE[1]-6))
        pg.draw.line(surface, trim, (x+4,y+14),(x+CORE_SIZE[0]-5,y+14))
        if secret or boss:
            for corner in (x+2,x+CORE_SIZE[0]-4):
                pg.draw.rect(surface,edge,(corner,y+2,2,2))
                pg.draw.rect(surface,edge,(corner,y+CORE_SIZE[1]-4,2,2))
        track = pg.Rect(x+5,top,TRACK_WIDTH,DISPLAY_TRACK)
        pg.draw.rect(surface, '#463b33', track.inflate(2,2))
        pg.draw.rect(surface, track_color, track)
        for offset in (DISPLAY_TRACK//4,DISPLAY_TRACK//2,DISPLAY_TRACK*3//4):
            pg.draw.line(surface,grid,(track.left,top+offset),(track.right-1,top+offset))
        h=max(1,round(reel.bar_height*scale)); by=max(0,min(DISPLAY_TRACK-h,round(reel.bar_y*scale-h/2)))
        if h not in self.zones:
            zone=pg.Surface((TRACK_WIDTH,h),pg.SRCALPHA)
            zone.fill('#83a775');pg.draw.rect(zone,'#c0d2a0',zone.get_rect(),1)
            self.zones[h]=zone
        surface.blit(self.zones[h],(x+5,top+by))
        # fish_image remains a compatible argument for original preview callers,
        # but never influences this tracking target (including known species).
        elapsed=getattr(reel,'elapsed',0)
        fish_image=(self.secret_markers[int(elapsed*8)%8] if secret else
                    self.boss_markers[int(elapsed*4)%4] if boss else self.marker)
        fy=max(4,min(DISPLAY_TRACK-4,round(reel.fish_y*scale)))
        clip=surface.get_clip();surface.set_clip(track.clip(clip))
        surface.blit(fish_image,fish_image.get_rect(center=(track.centerx,top+fy)))
        surface.set_clip(clip)
        pg.draw.rect(surface,'#655547',(x+23,top-1,4,DISPLAY_TRACK+2))
        pg.draw.rect(surface,'#b7b09f',(x+24,top,2,DISPLAY_TRACK))
        fill=round(DISPLAY_TRACK*max(0,min(100,reel.progress))/100)
        if fill: pg.draw.rect(surface,progress,(x+24,top+DISPLAY_TRACK-fill,2,fill))
        percentage=round(reel.progress)
        if percentage not in self.percentages: self.percentages[percentage] = self.font.render(f'{percentage}%',False,'#34251f')
        text=self.ready_label if getattr(reel, 'ready_remaining', 0) > 0 else self.percentages[percentage]
        surface.blit(text,text.get_rect(center=(x+CORE_SIZE[0]//2,y+8)))
        return bounds
