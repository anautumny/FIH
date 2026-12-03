"""Native layered scenery, surface-aware details and lightweight world animation."""
import math
import random
from pathlib import PurePosixPath

import pygame
from fih.world.scenery import light_anchor


class SurfaceMap:
    """Actual tile alpha, rather than treating an entire support tile as dry land."""
    def __init__(self, assets, data):
        self.width, self.height = data['world_size']
        self.ground = data['ground_y']
        self.land = pygame.Mask((self.width, self.height))
        self.solid = pygame.Mask((self.width, self.height))
        self.water = pygame.Mask((self.width, self.height))
        self.top = {}
        masks = {}
        for tile in data['tiles']:
            path = tile['asset'] + '/00.png' if tile['animated'] else tile['asset']
            if path not in masks: masks[path] = pygame.mask.from_surface(assets.image(path))
            mask = masks[path]
            position = tile['x'], tile['y']
            name = PurePosixPath(path).name
            water = '/water/' in path or name.startswith('deep_')
            land = name.startswith(('ground_', 'top_'))
            if water: self.water.draw(mask, position)
            else: self.solid.draw(mask, position)
            if land: self.land.draw(mask, position)
            if tile['y'] == self.ground:
                if name.startswith('top_'): self.top[tile['x']//16] = 'land'
                elif name.startswith('deck_'): self.top[tile['x']//16] = 'dock'
        self.water.erase(self.solid, (0, 0))
        # Static geometry: one native mask texture per cached world lets SDL
        # clip whole effect layers, instead of Python inspecting every pixel.
        self.water_clip = self.water.to_surface(setcolor=(255,255,255,255),unsetcolor=(0,0,0,0))

    def at(self, mask, x, y):
        x, y = int(x), int(y)
        return 0 <= x < self.width and 0 <= y < self.height and bool(mask.get_at((x, y)))

    def water_at(self, x, y): return self.at(self.water, x, y)
    def land_at(self, x, y): return self.at(self.land, x, y)
    def soil_at(self, x): return self.top.get(int(x)//16) == 'land'

    def clip_to_water(self, surface, camera):
        width,height=surface.get_size()
        source=pygame.Rect(camera,0,width,height).clip(self.water_clip.get_rect())
        if camera<0:surface.fill((0,0,0,0),(0,0,min(width,-camera),height))
        if camera+width>self.width:
            start=max(0,self.width-camera)
            surface.fill((0,0,0,0),(start,0,width-start,height))
        if height>self.height:surface.fill((0,0,0,0),(0,self.height,width,height-self.height))
        if source.width and source.height:
            surface.blit(self.water_clip,(source.x-camera,source.y),source,special_flags=pygame.BLEND_RGBA_MULT)

    def rooted(self, x, image):
        bounds = image.get_bounding_rect()
        for px in range(image.get_width()):
            if any(image.get_at((px, y)).a for y in range(max(bounds.top, bounds.bottom-2), bounds.bottom)):
                if not self.soil_at(x + px): return False
        return True


class ParallaxBackground:
    def __init__(self, assets, metadata):
        self.factors = metadata['parallax']
        self.phases = {}
        for phase, layers in metadata['backgrounds'].items():
            self.phases[phase] = {}
            for name, path in layers.items():
                image = assets.image(path)
                mirror=assets.image(path,flip_x=True)
                self.phases[phase][name] = ((image.premul_alpha(),mirror.premul_alpha())
                                           if name=='clouds' else (image,mirror))
        self.key, self.blended = None, {}

    def draw(self, surface, camera, phase, seconds, clock=None):
        first, second, amount = clock.sky_blend if clock is not None else (phase, phase, 0)
        key = first, second, round(amount * 64)
        if key != self.key:
            self.blended = {}
            for name in ('sky', 'clouds', 'far', 'mid', 'near'):
                images = []
                for mirrored in (0, 1):
                    a, b = self.phases[first][name][mirrored], self.phases[second][name][mirrored]
                    if key[2] == 0 or first == second: result = a
                    elif key[2] == 64: result = b
                    else:
                        weight=round(key[2]*255/64)
                        if name=='clouds':
                            result=a.copy();result.fill((255-weight,)*4,special_flags=pygame.BLEND_RGBA_MULT)
                            layer=b.copy();layer.fill((weight,)*4,special_flags=pygame.BLEND_RGBA_MULT)
                            result.blit(layer,(0,0),special_flags=pygame.BLEND_RGBA_ADD)
                        else:
                            # Matching terrain masks allow SDL's fast color
                            # fade, with no silhouette morph or alpha holes.
                            result=a.copy();layer=b.copy();layer.set_alpha(weight);result.blit(layer,(0,0))
                    images.append(result)
                self.blended[name] = images
            self.key = key
        surface.blit(self.blended['sky'][0], (0, 0))
        for name in ('clouds', 'far', 'mid', 'near'):
            offset = round(camera * self.factors[name] + (seconds * .35 if name == 'clouds' else 0)) % 960
            index, shift = divmod(offset, 480)
            flags=pygame.BLEND_PREMULTIPLIED if name=='clouds' else 0
            surface.blit(self.blended[name][index], (-shift, 0),special_flags=flags)
            if shift: surface.blit(self.blended[name][1-index], (480-shift, 0),special_flags=flags)


class EnvironmentDepth:
    def __init__(self, assets, data, art, region):
        self.art, self.data, self.region = art, data, region
        self.surfaces = SurfaceMap(assets, data)
        art.surface_map = self.surfaces
        self.enabled = bool(data.get('environment_depth'))
        self.animations, self.foreground, self.boats = {}, [], []
        self.supports, self.chunks, self.edges, self.shadows, self.reflectors = [], [], [], [], []
        self.foam = []
        self.falls = []
        if not self.enabled: return
        metadata = data['environment_depth']
        self.background = ParallaxBackground(assets, metadata)
        self.decorations = {}
        for name, path in metadata['decorations'].items():
            if name in ('bird','fish_shadow'): continue
            image = assets.image(path)
            art.register(image, path)
            self.decorations[name] = image
        self.birds = assets.animation(metadata['decorations']['bird'])
        self.fish = assets.animation(metadata['decorations']['fish_shadow'])
        for image in self.fish: image.set_alpha(50)
        for path, folder in metadata['animations'].items():
            original = assets.image(path)
            frames = assets.animation(folder)
            for frame in frames: art.register(frame, path)
            self.animations[original] = frames, 'waterfall' in path
        for prop in data['props']:
            image = assets.image(prop['asset'])
            x,bottom = prop['x'],prop['bottom']
            item = x,bottom,image
            path = prop['asset']
            if 'waterfall' in path:self.falls.append((x+image.get_width()/2,194))
            if 'boat_' in path:
                self.boats.append(item)
                self.reflectors.append((x+image.get_width()/2, bottom-2, (156,123,83), 24))
            elif bottom >= 240 and any(word in path for word in ('rocks','seaweed','coral','crystal')):
                self.foreground.append(item)
                if 'rocks' in path: self.reflectors.append((x+image.get_width()/2,bottom+1,(112,130,126),12))
            if bottom == data['ground_y'] and not any(word in path for word in ('marker','rail','lantern')):
                width = min(54, image.get_width()-4)
                shadow = pygame.Surface((width,4),pygame.SRCALPHA)
                pygame.draw.ellipse(shadow,(35,38,35,38),shadow.get_rect())
                self.shadows.append((round(x+image.get_width()/2-width/2),bottom,shadow))
            if any(word in path for word in ('lantern','brazier','beacon')):
                cx,_=light_anchor(image,x,bottom)
                water=next((cx+offset for offset in (0,-4,4,-8,8,-12,12,-20,20) if self.surfaces.water_at(cx+offset,196)),None)
                if water is not None:self.reflectors.append((water,196,(222,182,107),16))
        self.skip = set(self.foreground+self.boats)
        self.supports = sorted({tile['x'] for tile in data['tiles'] if 'support_' in tile['asset']})
        self.dock_joints = []
        for x,kind in self.surfaces.top.items():
            if kind=='dock' and x%2==0: self.dock_joints.append(x*16+2)
        for x in self.supports:
            self.reflectors.append((x+8,200,(92,103,102),9))
        for x in range(1,self.surfaces.width-1,3):
            for y in range(190,260,3):
                if self.surfaces.water_at(x,y) and any(self.surfaces.land_at(x+dx,y+dy) for dx,dy in ((-1,0),(1,0),(0,-1))):
                    self.foam.append((x,y))
        self._terrain(assets)

    def animated(self, image, x, seconds, context):
        if context is not None and image in self.animations:
            frames, waterfall = self.animations[image]
            index = int(seconds * (4 if waterfall else .8) + x*.013)
            image = frames[index%3] if waterfall else frames[(0,1,0,2)[index%4]]
        return self.art.variant(image, context)

    def _terrain(self, assets):
        ground = self.data['ground_y']
        width = self.surfaces.width
        overlay = pygame.Surface((width,100),pygame.SRCALPHA)
        edges = pygame.Surface((width,4),pygame.SRCALPHA)
        rng = random.Random(1749+sum(map(ord,self.region)))
        if self.region in ('level_01','level_03','level_04'):
            for x in range(0,width,16):
                if rng.random()<.4: edges.blit(self.decorations['grass_edge'],(x,0))
            for x in range(width):
                if not self.surfaces.soil_at(x):edges.fill((0,0,0,0),(x,0,1,4))
        # Irregular world-space patches break the 16px tile repeat, without
        # changing the walk plane or scattering props on untested surfaces.
        for x in range(0,width,53):
            for y in (13,49,81):
                offset = rng.randrange(-6,7)
                patch=self.decorations['soil_'+str(rng.randrange(4))].copy();patch.set_alpha(85)
                overlay.blit(patch,(x+offset,y))
                if rng.random()<.45:
                    patch=self.decorations['pebbles_'+str(rng.randrange(3))].copy();patch.set_alpha(110)
                    overlay.blit(patch,(x+offset,y+7))
        for y in (20,49,75):
            for x in range(0,width,39):
                image=self.decorations['soil_'+str((x//39+y)%4)]
                colors=[image.get_at((px,py)) for px in range(32) for py in range(16) if image.get_at((px,py)).a]
                color=min(colors,key=lambda c:sum(c[:3]))
                py=y+rng.randrange(-2,3)
                pygame.draw.line(overlay,(*color[:3],28),(x,py),(x+rng.randrange(17,34),py))
        if self.region in ('level_01','level_03','level_04','level_05'):
            for x in range(9,width,47):
                if self.surfaces.soil_at(x): overlay.blit(self.decorations['moss'],(x,7+x%5))
        for p in self.data['props']:
            if any(word in p['asset'] for word in ('mangrove','palm_','pine_','dead_tree')) and p['bottom']==ground:
                image=assets.image(p['asset'])
                bounds=image.get_bounding_rect()
                xs=[x for x in range(image.get_width()) if image.get_at((x,bounds.bottom-1)).a]
                center=p['x']+(sum(xs)/len(xs) if xs else image.get_width()/2)
                overlay.blit(self.decorations['roots'],(round(center)-16,0))
        # Only opaque earth pixels receive roots/strata/pebbles.
        with pygame.PixelArray(overlay) as pixels:
            for x in range(width):
                for y in range(100):
                    if not self.surfaces.land_at(x,ground+y): pixels[x,y]=0
        for x in range(0,width,128):
            chunk=overlay.subsurface((x,0,min(128,width-x),100)).copy()
            self.art.register(chunk,'runtime/tiles/ground_detail.png')
            self.chunks.append((x,chunk))
            edge=edges.subsurface((x,0,min(128,width-x),4)).copy()
            self.art.register(edge,'runtime/grass_edge.png')
            self.edges.append((x,edge))

    def draw_terrain(self,surface,camera,context):
        if not self.enabled: return
        for x,image in self.chunks:
            if -128 < x-camera < 480:
                surface.blit(self.art.variant(image,context),(x-camera,self.data['ground_y']))
        for x,image in self.edges:
            if -128<x-camera<480:
                surface.blit(self.art.variant(image,context),(x-camera,self.data['ground_y']-2))
        brace=self.art.variant(self.decorations['brace'],context)
        for x in self.supports:
            if -32 < x-camera < 480 and all(self.surfaces.top.get(px//16)=='dock' for px in (x-8,x+23)):
                surface.blit(brace,(x-camera-8,self.data['ground_y']+7))
        for x in self.dock_joints:
            if 0<=x-camera<480:
                pygame.draw.line(surface,(83,63,51),(x-camera,self.data['ground_y']+3),(x-camera,self.data['ground_y']+5))
                if x-camera+2<surface.get_width():surface.set_at((x-camera+2,self.data['ground_y']+3),(188,164,125))
        for x,bottom,image in self.shadows:
            if -image.get_width()<x-camera<480: surface.blit(image,(x-camera,bottom))

    def draw_life(self,surface,camera,seconds,context):
        if not self.enabled: return
        if context is not None and context[2] == 0 and self.region!='final_boss' and seconds%37<6:
            x=round(seconds%37*95-40)
            image=self.birds[int(seconds*3)%2]
            surface.blit(image,(x,60+round(math.sin(seconds)*3)))
        for index in range(4):
            wx=(131+index*233)%self.surfaces.width+math.sin(seconds*.25+index)*24
            wy=217+index%2*12
            if -12<wx-camera<480 and self.surfaces.water_at(wx,wy):
                surface.blit(self.fish[int(seconds*2+index)%2],(round(wx-camera),wy))

    def draw_reflections(self,surface,camera,seconds,context,*,lights=False):
        if not self.enabled: return
        overlay=self.art.overlay
        overlay.fill((0,0,0,0))
        for cx,y,color,width in self.reflectors:
            if not -40<cx-camera<520: continue
            lamp=color==(222,182,107)
            if lamp!=lights:continue
            if lamp and (context is None or context[2]==0): continue
            for row in range(9 if lamp else 4):
                py=y+row*4
                px=round(cx+math.sin(seconds*1.6+row)*2)
                half=max(1,width//2-row)
                for x in range(px-half,px+half,2):
                    if self.surfaces.water_at(x,py):
                        alpha=round((155-row*13)*context[2]/4) if lamp else 60-row*10
                        for point in (x,x+1):
                            if self.surfaces.water_at(point,py) and 0<=point-camera<480:
                                overlay.set_at((point-camera,py),(*color,alpha))
        if lights:
            surface.blit(overlay,(0,0))
            return
        for cx,y in self.falls:
            if -40<cx-camera<520:
                for row in range(3):
                    half=12+row*4+round(math.sin(seconds*3+row)*2)
                    self.water_line(overlay,camera,round(cx)-half,round(cx)+half,y+row*3,(190,219,208,100-row*22))
        for index,(x,y) in enumerate(self.foam):
            if 0<=x-camera<480 and (int(seconds*3)+index)%5<2:
                self.water_line(overlay,camera,x,x+1,y,(208,217,201,65))
        surface.blit(overlay,(0,0))

    def water_line(self,surface,camera,left,right,y,color):
        """Keep each pixel of short wakes/foam off soil, decks and pillars."""
        for wx in range(max(left,camera),min(right+1,camera+surface.get_width())):
            if self.surfaces.water_at(wx,y):surface.set_at((wx-camera,y),color)

    def draw_boats(self,surface,camera,seconds,context):
        if not self.enabled:return
        for x,bottom,image in self.boats:
            if not -image.get_width()<x-camera<480:continue
            bob=round(math.sin(seconds*1.4+x)*.9)
            post=self.art.variant(self.decorations['mooring_post'],context)
            surface.blit(post,(x-camera-8,self.data['ground_y']-14))
            pygame.draw.lines(surface,(103,82,59),False,((x-camera-4,self.data['ground_y']-7),
                (x-camera+1,self.data['ground_y']+6),(x-camera+9,bottom-11+bob)),1)
            surface.blit(self.art.variant(image,context),(x-camera,bottom-image.get_height()+bob))
            for offset in (-5,image.get_width()-3):
                wx=x+offset;wy=bottom+bob
                self.water_line(surface,camera,wx,wx+7,wy,(132,172,172))

    def draw_foreground(self,surface,camera,seconds,context):
        if not self.enabled:return
        seabed=self.art.variant(self.decorations['seabed'],context)
        for x,bottom,image in self.foreground:
            if -image.get_width()<x-camera<480:
                surface.blit(seabed,(round(x+image.get_width()/2)-16-camera,264))
        for x,bottom,image in self.foreground:
            if -image.get_width()<x-camera<480:
                surface.blit(self.animated(image,x,seconds,context),(x-camera,bottom-image.get_height()))
