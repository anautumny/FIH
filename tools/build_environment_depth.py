"""Native Pygame-only detail assets and placement repair, retaining original art.

Build Balaring first: .runtime/python.exe tools/build_environment_depth.py --region level_01
Build all after inspection: ... --all
Original maps/placements are kept under artwork/source/maps_before_depth/.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import pygame

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'environment_depth_manifest.json'
BASE = ROOT / 'artwork/source/maps_before_depth'
INVARIANTS = ('id', 'world_size', 'viewport', 'ground_y', 'walk_bounds', 'spawn', 'npcs', 'fishing_zones')


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def png(path):
    return pygame.image.load(str(ROOT / path)).convert_alpha()


def save(image, path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(image, str(path))
    relative = path.relative_to(ROOT).as_posix()
    records.append({'path': relative, 'size': list(image.get_size())})
    return relative


def split_sky(source, folder, phase, records):
    """Separate existing flat silhouettes; do not redraw or upscale the landscape."""
    image = png(source)
    colors, rows = Counter(), {}
    for y in range(100, 270):
        for x in range(480):
            color = tuple(image.get_at((x, y)))
            colors[color] += 1
            rows.setdefault(color, set()).add(y)
    land = {c for c, n in colors.items() if n > 1000 and len(rows[c]) > 18}
    minima = {c: min(y for y in range(270) if any(tuple(image.get_at((x, y))) == c for x in range(480))) for c in land}
    order = sorted(land, key=lambda c: minima[c])
    groups = {c: ('far' if i == 0 else 'near' if i == len(order)-1 else 'mid') for i, c in enumerate(order)}
    region_name=folder.parent.name
    if region_name=='sipalay_shores' and land:
        # Karst facets belong to their rock, and palms to their shoreline.
        # Splitting by shade alone would detach trunks during parallax.
        base=max(land,key=lambda c:colors[c]);dark=min(land,key=lambda c:sum(c[:3]))
        groups={c:('near' if c in (base,dark) else 'far') for c in land}
    elif region_name=='banago_coast' and land:
        base=max(land,key=lambda c:colors[c]);light=max(land,key=lambda c:sum(c[:3]))
        groups={c:('near' if c==base else 'far' if c==light else 'mid') for c in land}
    layers = {name: pygame.Surface((480, 270), pygame.SRCALPHA) for name in ('sky', 'clouds', 'far', 'mid', 'near')}
    sky_rows = []
    previous = tuple(image.get_at((0, 0)))
    for y in range(270):
        remaining = Counter(tuple(image.get_at((x, y))) for x in range(480) if tuple(image.get_at((x, y))) not in land)
        # Deep mountain valleys can expose fewer than 80 sky pixels in a row.
        # Still use their actual gradient shade; carrying the previous row's
        # shade misidentified those small sky wedges as detached terrain.
        if remaining:
            previous = remaining.most_common(1)[0][0]
        sky_rows.append(previous)
        pygame.draw.line(layers['sky'], previous, (0, y), (479, y))
    # Small rock facets, window pixels and shoreline accents belong to their
    # landscape, too. Leaving them in the fixed sky detaches them on scrolling.
    for x in range(480):
        landscape = None
        for y in range(270):
            color = tuple(image.get_at((x, y)))
            if region_name == 'the_abyss':
                # This fixed legendary backdrop contains submerged ruins,
                # rather than the terrestrial mountain/cloud silhouettes.
                layers[groups.get(color,'sky')].set_at((x,y),color)
                continue
            if phase == 'night' and min(color[:3]) >= 175:
                layers['sky'].set_at((x,y),color)
                continue
            if region_name != 'the_abyss' and color[:3] == (244,211,154):
                # The warm sun can be darker than a pale morning sky, so a
                # brightness test alone misclassifies it as a terrain accent.
                continue
            if color in land:
                landscape = groups[color]
                layers[landscape].set_at((x, y), color)
            elif landscape is None:
                if color == sky_rows[y]: continue
                if region_name == 'the_abyss' or (phase == 'night' and min(color[:3]) >= 175):
                    layers['sky'].set_at((x, y), color)
                elif land:
                    # Accent shades at the top of a mountain/structure may
                    # occur too rarely to enter the dominant terrain palette.
                    # Daytime celestial objects are restored separately below.
                    if sum(color[:3]) <= sum(sky_rows[y][:3]) + 18:
                        nearest = min(land, key=lambda c: sum((a-b)**2 for a,b in zip(c[:3],color[:3])))
                        layers[groups[nearest]].set_at((x, y), color)
            elif color != sky_rows[y]:
                layers[landscape].set_at((x, y), color)

    if region_name != 'the_abyss' and phase != 'night':
        restore_sky_objects(image, layers, sky_rows, phase)
    # Complete the portions of mountains originally hidden by nearer scenery.
    # These layers move independently, so an upper mountain belt cannot retain
    # the cutouts left by the original foreground mountains and tree tops.
    for name in (() if region_name == 'the_abyss' else ('far', 'mid')):
        tops = {x: next((y for y in range(270) if layers[name].get_at((x,y)).a), None) for x in range(480)}
        occupied = [x for x,y in tops.items() if y is not None]
        # A completely occluded column needs its neighbours' ridge height;
        # otherwise one-pixel vertical sky seams survive the downward fill.
        for x in range(480):
            if tops[x] is not None or not occupied: continue
            left = next((i for i in range(x-1,-1,-1) if tops[i] is not None), None)
            right = next((i for i in range(x+1,480) if tops[i] is not None), None)
            if left is not None and right is not None:
                top = round(tops[left] + (tops[right]-tops[left])*(x-left)/(right-left))
                neighbour = min((left,right),key=lambda i:abs(x-i))
            else:
                neighbour = left if left is not None else right
                top = tops[neighbour]
            layers[name].set_at((x,top),layers[name].get_at((neighbour,tops[neighbour])))
        for x in range(480):
            previous = None
            for y in range(270):
                color = layers[name].get_at((x, y))
                if color.a: previous = color
                elif previous is not None: layers[name].set_at((x, y), previous)
    # A closed distant shoreline remains behind the separately scrolling tree
    # trunks, so parallax cannot expose pale sky slits below the horizon.
    pygame.draw.rect(layers['far'], image.get_at((0,269)), (0,176,480,94))
    result = {}
    for name, layer in layers.items():
        result[name] = save(layer, folder / 'backgrounds' / name / (phase + '.png'), records)
    return result


def restore_sky_objects(original, layers, sky_rows, phase):
    """Reuse the same native clouds/sun from the unobscured port source art.

    The regional enhanced skies share these objects and positions. Patag's
    mountains cover most of one cloud and the sunset sun in the flattened PNG;
    extracting only their visible pixels creates floating wedges on parallax.
    The port has intact copies, so no new artwork or scaling is needed.
    """
    reference = png(f'assets/environments/banago_coast/enhanced/sky/{phase}.png')
    mask = pygame.Mask((480, 130))
    for y in range(130):
        base = Counter(tuple(reference.get_at((x, y))) for x in range(480)).most_common(1)[0][0]
        for x in range(480):
            color = reference.get_at((x, y))
            if color[:3] == (244,211,154) or sum(color[:3]) > sum(base[:3]) + 18:
                mask.set_at((x, y))
    for component in mask.connected_components(12):
        rect = component.get_bounding_rects()[0]
        cloud = 20 <= rect.width <= 110 and 3 <= rect.height <= 20
        sun = 24 <= rect.width <= 36 and 24 <= rect.height <= 36
        if not (cloud or sun): continue
        visible = Counter(tuple(original.get_at((x, y)))
                          for y in range(rect.top, rect.bottom) for x in range(rect.left, rect.right)
                          if component.get_at((x, y)) and
                          sum(original.get_at((x, y))[:3]) > sum(sky_rows[y][:3]) + 18)
        color = visible.most_common(1)[0][0] if visible else reference.get_at(rect.center)
        # First erase the clipped copy, including pixels behind the old hills.
        for y in range(rect.top, rect.bottom):
            pygame.draw.line(layers['sky'], sky_rows[y], (rect.left, y), (rect.right-1, y))
            for x in range(rect.left, rect.right):
                if component.get_at((x, y)):
                    layers['clouds' if cloud else 'sky'].set_at((x, y), color)


def kind_map(map_data):
    result = {}
    for tile in map_data['tiles']:
        name = Path(tile['asset']).name
        if tile['y'] == map_data['ground_y']:
            if name.startswith('top_'): result[tile['x']//16] = 'land'
            elif name.startswith('deck_'): result[tile['x']//16] = 'dock'
    return result


def stable_landscape_geometry(backgrounds):
    """Keep the approved morning contours; change palette, not object geometry."""
    for name in ('far','mid','near'):
        reference=png(backgrounds['morning'][name])
        def colors(image):
            values=iter(pygame.image.tobytes(image,'RGBA'))
            return sorted({c for c in zip(values,values,values,values) if c[3]},key=lambda c:sum(c[:3]))
        original_colors=colors(reference)
        for phase,layers in backgrounds.items():
            if phase=='morning':continue
            target=png(layers[name]);target_colors=colors(target)
            if not original_colors or not target_colors:continue
            result=reference.copy()
            mapping={reference.map_rgb(c):result.map_rgb(target_colors[min(len(target_colors)-1,round(i*(len(target_colors)-1)/max(1,len(original_colors)-1)))])
                     for i,c in enumerate(original_colors)}
            with pygame.PixelArray(reference) as source,pygame.PixelArray(result) as pixels:
                for x in range(480):
                    for y in range(270):pixels[x,y]=mapping.get(source[x,y],0)
            pygame.image.save(result,str(ROOT/layers[name]))


def footprint(image):
    rect = image.get_bounding_rect()
    xs = [x for x in range(image.get_width()) for y in range(max(rect.top, rect.bottom-2), rect.bottom)
          if image.get_at((x, y)).a]
    return min(xs), max(xs), image.get_height() - rect.bottom


def natural(path):
    return any(word in Path(path).stem for word in ('grass', 'mangrove', 'palm', 'pine', 'flower', 'fern', 'bush', 'tree', 'rock', 'crystal'))


def repair_props(props, surface, ground, changes):
    fixed, used = [], set()
    for source in props:
        p = dict(source)
        image = png(p['asset'])
        if natural(p['asset']) and p['bottom'] < 230:
            p['bottom']=ground
            left, right, pad = footprint(image)
            candidates = [x for x in range(max(0, p['x']-32), p['x']+33)
                          if all(surface.get(wx//16) == 'land' for wx in range(x+left, x+right+1))]
            if not candidates:
                changes.append({'removed_unrooted': source})
                continue
            p['x'] = min(candidates, key=lambda x: abs(x-p['x']))
            p['bottom'] += pad
        if 'shell' in p['asset'] and p['bottom'] == ground:
            left, right, pad = footprint(image)
            candidates = [x for x in range(max(0, p['x']-48), p['x']+49)
                          if all(surface.get(wx//16) == 'land' for wx in range(x+left, x+right+1))]
            if not candidates:
                changes.append({'removed_unsupported_shell': source})
                continue
            p['x'] = min(candidates, key=lambda x: abs(x-p['x']))
            p['bottom'] += pad
        key = p['asset'], p['x'], p['bottom']
        near_duplicate = natural(p['asset']) and any(asset==p['asset'] and bottom==p['bottom'] and abs(x-p['x'])<image.get_width()//2 for asset,x,bottom in used)
        if key in used or near_duplicate:
            changes.append({'removed_duplicate': source})
            continue
        used.add(key)
        if p != source: changes.append({'before': source, 'after': p})
        fixed.append(p)
    return fixed


def detail_assets(folder, region_root, region, records):
    top = png((region_root/'enhanced/tiles/top_00.png').as_posix())
    soil = png((region_root/'enhanced/tiles/ground_00.png').as_posix())
    deck = png((region_root/'enhanced/tiles/deck_00.png').as_posix())
    def palette(image):
        return [color for color, _ in Counter(tuple(image.get_at((x,y))) for x in range(16) for y in range(16)
                                             if image.get_at((x,y)).a).most_common()]
    earth, wood, greens = palette(soil), palette(deck), palette(top)
    dark, light = min(earth, key=lambda c: sum(c[:3])), max(earth, key=lambda c: sum(c[:3]))
    trim = min(wood, key=lambda c: sum(c[:3]))
    timber = max(wood, key=lambda c: sum(c[:3]))
    rng = random.Random(927 + sum(map(ord, region)))
    assets = {}
    for index in range(4):
        image = pygame.Surface((32, 16), pygame.SRCALPHA)
        for i in range(7):
            x, y = rng.randrange(2, 29), rng.randrange(2, 13)
            pygame.draw.line(image, dark, (x, y), (x+rng.randrange(1, 4), y))
            if i % 2 == 0: pygame.draw.line(image, light, (x, y-1), (x+1, y-1))
        assets['soil_'+str(index)] = save(image, folder/'decorations'/f'soil_{index:02}.png', records)
    root = pygame.Surface((32, 12), pygame.SRCALPHA)
    for points in (((16,0),(14,4),(8,7),(3,8)), ((17,0),(19,5),(25,6),(29,10)), ((15,2),(13,8),(14,11))):
        pygame.draw.lines(root, dark, False, points, 2)
        pygame.draw.lines(root, light, False, points, 1)
    assets['roots'] = save(root, folder/'decorations/roots_00.png', records)
    moss = pygame.Surface((16, 6), pygame.SRCALPHA)
    green = next((c for c in greens if c[1] > c[0] and c[1] > c[2]), greens[0])
    for x in (0,1,4,5,6,9,10,12,15):
        pygame.draw.line(moss, green, (x,0), (x,1+x%3))
    assets['moss'] = save(moss, folder/'decorations/moss_00.png', records)
    edge=pygame.Surface((16,4),pygame.SRCALPHA)
    for x,height in ((1,1),(5,2),(6,1),(12,1),(14,2)):
        pygame.draw.line(edge,green,(x,3),(x,3-height))
    assets['grass_edge']=save(edge,folder/'decorations/grass_edge_00.png',records)
    for index in range(3):
        pebble = pygame.Surface((12, 6), pygame.SRCALPHA)
        for x, y, size in ((1,3,2+index), (7,2,2), (10,4,1)):
            pygame.draw.rect(pebble, dark, (x,y,size,2))
            pygame.draw.line(pebble, light, (x,y), (x+max(0,size-2),y))
        assets['pebbles_'+str(index)] = save(pebble, folder/'decorations'/f'pebbles_{index:02}.png', records)
    brace = pygame.Surface((32, 24), pygame.SRCALPHA)
    pygame.draw.lines(brace, trim, False, ((0,0),(15,19),(31,0)), 3)
    pygame.draw.lines(brace, timber, False, ((1,0),(15,17),(30,0)), 1)
    assets['brace'] = save(brace, folder/'decorations/brace_00.png', records)
    post = pygame.Surface((8, 22), pygame.SRCALPHA)
    pygame.draw.rect(post, trim, (2,0,5,22));pygame.draw.rect(post,timber,(3,1,2,20))
    pygame.draw.line(post,light,(0,6),(7,6));pygame.draw.line(post,light,(0,8),(7,8))
    assets['mooring_post'] = save(post, folder/'decorations/mooring_post_00.png', records)
    seabed=pygame.Surface((32,8),pygame.SRCALPHA)
    for x in range(32):
        y=1+(x//4)%3
        pygame.draw.line(seabed,(*dark[:3],150),(x,y),(x,7))
        if x%5<3:seabed.set_at((x,y),(*light[:3],100))
    assets['seabed']=save(seabed,folder/'decorations/seabed_00.png',records)
    for index in range(2):
        bird = pygame.Surface((9,5),pygame.SRCALPHA)
        pygame.draw.lines(bird, dark,False,((0,0 if index else 3),(4,3),(8,0 if index else 3)),1)
        save(bird,folder/'animations/bird'/f'{index:02}.png',records)
        fish = pygame.Surface((12,5),pygame.SRCALPHA)
        pygame.draw.polygon(fish,dark,((1,2),(4,0),(9,1),(11,0 if index else 4),(10,2),(11,4 if index else 0),(8,4),(4,4)))
        save(fish,folder/'animations/fish_shadow'/f'{index:02}.png',records)
    assets['bird'] = (folder/'animations/bird').relative_to(ROOT).as_posix()
    assets['fish_shadow'] = (folder/'animations/fish_shadow').relative_to(ROOT).as_posix()
    return assets


def animations(paths, folder, records):
    result = {}
    for path in paths:
        name = Path(path).stem
        if not any(word in name for word in ('grass', 'mangrove', 'palm', 'pine', 'seaweed', 'fern', 'waterfall')):
            continue
        source = png(path)
        target = folder/'animations'/name
        for index, shift in enumerate((0, 1, -1)):
            image = pygame.Surface(source.get_size(), pygame.SRCALPHA)
            for y in range(source.get_height()):
                dx = shift if y < source.get_height() * .65 else 0
                image.blit(source,(dx,y),(0,y,source.get_width(),1))
            if 'waterfall' in name:
                image = source.copy()
                palette = {tuple(source.get_at((x,y))) for x in range(source.get_width()) for y in range(source.get_height())
                           if source.get_at((x,y)).a and source.get_at((x,y)).g > source.get_at((x,y)).r + 35 and source.get_at((x,y)).b > source.get_at((x,y)).r + 45}
                light = max(palette,key=lambda c:sum(c[:3])) if palette else None
                for x in range(source.get_width()):
                    for y in range(source.get_height()):
                        c = source.get_at((x,y))
                        if tuple(c) in palette and (y-index*5)%23<5 and x%9 in (0,1):
                            if light: image.set_at((x,y),light)
            save(image,target/f'{index:02}.png',records)
        result[path] = target.relative_to(ROOT).as_posix()
    return result


def repair_scenic_layout(data,details,folder,region_root,region,records,changes):
    """Curated street furniture; preserve NPCs, walk plane and fishing bounds."""
    ground=data['ground_y']
    if region=='level_01':
        source_path=(region_root/'enhanced/props/mangrove_00.png').as_posix()
        image=png(source_path)
        browns=Counter(tuple(image.get_at((x,y))) for x in range(68) for y in range(55,89)
                       if image.get_at((x,y)).a and image.get_at((x,y)).r>image.get_at((x,y)).g+8)
        dark=min(browns,key=lambda c:sum(c[:3]));light=max(browns,key=lambda c:sum(c[:3]));wood=browns.most_common(1)[0][0]
        image.fill((0,0,0,0),(0,59,68,30))
        pygame.draw.polygon(image,dark,((27,58),(41,58),(37,72),(35,86),(31,86),(30,72)))
        pygame.draw.polygon(image,wood,((29,59),(38,59),(35,73),(34,86),(32,86),(32,71)))
        for points in (((32,72),(28,81),(22,88)),((35,74),(40,82),(46,88)),((33,79),(33,88))):
            pygame.draw.lines(image,dark,False,points,3)
            pygame.draw.lines(image,wood,False,points,1)
        pygame.draw.line(image,light,(30,61),(32,73))
        revised=save(image,folder/'props/mangrove_00.png',records)
        for p in data['props']:
            if p['asset']==source_path:p['asset']=revised
    if region=='level_04':
        original=png((region_root/'enhanced/props/waterfall_00.png').as_posix())
        bank=pygame.Surface((96,164),pygame.SRCALPHA)
        rock=original.get_at((35,90))
        # Use an actual rock pixel, excluding water/foam colors.
        palette=Counter(tuple(original.get_at((x,y))) for x in range(70) for y in range(94)
                        if original.get_at((x,y)).a and abs(original.get_at((x,y)).g-original.get_at((x,y)).r)<35)
        rock=palette.most_common(1)[0][0]
        pygame.draw.polygon(bank,rock,((17,30),(75,29),(92,90),(95,164),(0,164),(3,88)))
        bank.blit(original,(13,0))
        # Short native-pixel ledges/cracks clarify the rock face and spring
        # inlet; details remain on rock, away from the animated water stream.
        palette=sorted(palette,key=lambda c:sum(c[:3]))
        dark,light=palette[0],palette[-1]
        for points,color in ((((26,28),(23,39),(25,45)),dark),
                             (((69,42),(75,51),(74,60)),dark),
                             (((20,62),(28,62)),light),
                             (((63,73),(73,73)),light),
                             (((42,13),(52,13)),light)):
            for first,second in zip(points,points[1:]):
                marks=pygame.Surface(bank.get_size(),pygame.SRCALPHA)
                pygame.draw.line(marks,color,first,second)
                for x in range(96):
                    for y in range(164):
                        c=bank.get_at((x,y))
                        if marks.get_at((x,y)).a and c.a and not (c.g>c.r+35 and c.b>c.r+45):
                            bank.set_at((x,y),color)
        revised=save(bank,folder/'props/waterfall_bank_00.png',records)
        for p in data['props']:
            if 'waterfall' in p['asset']:
                p.update(x=296 if p['x']<500 else 888,bottom=270,asset=revised,layer='landscape')
    poles={'level_01':(582,726),'level_02':(518,646),'level_03':(630,848),'level_04':(710,838),'level_05':()}
    signs={'level_01':(624,680),'level_02':(552,664,704),'level_03':(584,784),'level_04':(664,792),'level_05':(696,816)}
    lamps=[p for p in data['props'] if 'lantern_' in p['asset']]
    markers=[p for p in data['props'] if 'marker_' in p['asset']]
    data['props']=[p for p in data['props'] if p not in lamps+markers]
    if lamps:
        for x in poles.get(region,()):
            data['props'].append(dict(lamps[0],x=x,bottom=ground,layer='occluder'))
    if markers:
        source=png(markers[0]['asset'])
        palette=Counter(tuple(source.get_at((x,y))) for x in range(source.get_width()) for y in range(source.get_height()) if source.get_at((x,y)).a)
        dark=min(palette,key=lambda c:sum(c[:3]));light=max(palette,key=lambda c:sum(c[:3]))
        fill=palette.most_common(1)[0][0]
        image=pygame.Surface((31,24),pygame.SRCALPHA)
        pygame.draw.rect(image,dark,(12,10,4,14));pygame.draw.rect(image,fill,(13,11,2,13))
        points=((0,0),(21,0),(30,6),(21,12),(0,12))
        pygame.draw.polygon(image,fill,points);pygame.draw.lines(image,dark,True,points,1)
        pygame.draw.line(image,light,(2,1),(20,1))
        path=save(image,folder/'props/marker_compact.png',records)
        for x in signs[region]:data['props'].append(dict(markers[0],x=x,bottom=ground,asset=path,layer='back'))
    # Trunks, low boulders and lamps explicitly occupy the near walk-lane edge.
    # Buildings/counters keep their separate background/stall ordering.
    for p in data['props']:
        if p['bottom']==ground and any(word in p['asset'] for word in ('mangrove','palm_','pine_','dead_tree','rocks_','brazier','pavilion_')):
            p['layer']='occluder'
    if region=='level_05':
        data['props']=[p for p in data['props'] if not ('rocks_01' in p['asset'] and p['bottom']==ground and p['x'] not in (8,180))]
    for p in details.get(region,[]):
        if 'rock' in p['asset'] and p['bottom']<210:p['layer']='occluder'
    changes.append({'curated_lamp_posts':list(poles.get(region,())), 'compact_signs':list(signs.get(region,()))})


def tidy_scenic_layout(data,details,region,changes):
    """Give entrances, trees and fishing platforms deliberate breathing room."""
    props=data['props'];extras=details.get(region,[]);ground=data['ground_y']
    # Retain the original native tuft instead of wide reed strips in front of
    # shop counters. The larger reeds remain available in the asset library.
    tufts={'level_01':(12,126,484,510),'level_03':(98,240,454,554),
           'level_04':(20,300,472,628)}
    if region in tufts:
        props[:]=[p for p in props if 'grass_01' not in p['asset']]
        props.extend({'x':x,'bottom':ground,'layer':'back',
                      'asset':'assets/environments/shared/decorations/vegetation/grass_tuft.png'} for x in tufts[region])
    markers={'level_01':(680,),'level_02':(552,704),'level_03':(784,),
             'level_04':(792,),'level_05':(816,)}
    props[:]=[p for p in props if 'marker_' not in p['asset'] or p['x'] in markers.get(region,())]
    if region=='level_01':
        for p in props:
            if 'coastal_house' in p['asset']:p['x']=26
            elif 'net_00' in p['asset']:p['x']=526
        rails=[p for p in props if 'bamboo_rail' in p['asset']]
        props[:]=[p for p in props if p not in rails]
        if rails:props.append(dict(rails[0],x=600))
        for p in extras:
            if 'drying_rack' in p['asset']:p['x']=264
            elif 'fish_basket' in p['asset']:p['x']=390
            elif 'lifebuoy' in p['asset'] and p['x']<650:p.update(x=620,bottom=174)
        extras[:]=[p for p in extras if not p['asset'].endswith('/crate.png') and not ('lifebuoy' in p['asset'] and p['x']>650)]
        extras.append({'x':108,'bottom':ground,'layer':'ground',
                       'asset':'assets/environments/shared/decorations/props/barrel.png'})
    elif region=='level_02':
        props[:]=[p for p in props if not ('rocks_01' in p['asset'] and p['x']>300)]
        extras[:]=[p for p in extras if not p['asset'].endswith('/barrel.png')]
        for p in extras:
            if p['asset'].endswith('/crate.png') and p['x']<100:p['x']=94
    elif region=='level_03':
        for p in props+extras:
            if 'lily_00' in p['asset']:p['bottom']=196
    elif region=='level_04':
        props[:]=[p for p in props if not ('pine_00' in p['asset'] and p['x']==90)]
        for p in props:
            if 'pine_00' in p['asset']:
                if p['x']<50:p['layer']='back'
                elif p['x']==474:p['x']=448
        rails=[p for p in props if 'stone_rail' in p['asset']]
        props[:]=[p for p in props if p not in rails]
        if rails:props.append(dict(rails[0],x=728))
        extras[:]=[p for p in extras if not ('fern' in p['asset'] and p['x']==132)]
    elif region=='level_05':
        props[:]=[p for p in props if not ('rocks_00' in p['asset'] and p['bottom']==ground)]
        for p in props:
            if 'rocks_01' in p['asset'] and p['x']==8:p['layer']='back'
        extras[:]=[p for p in extras if not (p['asset'].endswith('/rock.png') and p['bottom']==ground)]
        for p in extras:
            if 'dead_tree' in p['asset']:p['layer']='occluder'
    elif region=='final_boss':
        extras[:]=[p for p in extras if 'abyss_crystal' not in p['asset']]
    for p in props:
        # The ball is at the top of this sprite and its tether hangs beneath;
        # centre the ball at the waterline rather than its transparent bottom.
        if 'buoy_00' in p['asset']:
            p.update(bottom=218,x=692 if region=='level_01' else 738)
    changes.append({'scenery_cleanup':region,'ground_props_explicit':True,
                    'retained_marker_positions':list(markers.get(region,()))})


def complete_submerged_foundations(data,folder,records,changes):
    """Extend original submerged rock/arch feet, behind actual solid tile masks."""
    solid=pygame.Mask(tuple(data['world_size']))
    for tile in data['tiles']:
        if '/water/' in tile['asset'] or Path(tile['asset']).name.startswith('deep_'):continue
        image=png(tile['asset']+'/00.png' if tile['animated'] else tile['asset'])
        solid.draw(pygame.mask.from_surface(image),(tile['x'],tile['y']))
    for p in data['props']:
        if not (data['ground_y']<p['bottom']<240 and any(name in p['asset'] for name in ('karst_','arch_'))):continue
        original=png(p['asset']);old_bottom=p['bottom'];top=old_bottom-original.get_height()
        karst='karst_' in p['asset'];inset=8 if karst else 0
        image=pygame.Surface((original.get_width()+inset*2,270-top),pygame.SRCALPHA)
        image.blit(original,(inset,0))
        if karst:p['x']-=inset
        # Continue each native foot column. A few existing stone-course seams
        # keep the extension consistent with the original masonry/limestone.
        for y in range(original.get_height()-1,image.get_height()):
            expansion=round(8*(y-original.get_height()+1)/max(1,image.get_height()-original.get_height())) if karst else 0
            for x in range(inset-expansion,inset+original.get_width()+expansion):
                sample=max(0,min(original.get_width()-1,x-inset))
                color=original.get_at((sample,original.get_height()-2))
                if not color.a:continue
                rgb=tuple(max(0,c-8) for c in color[:3]) if not karst and (y-original.get_height())%19==17 else color[:3]
                image.set_at((x,y),(*rgb,color.a))
        if karst:
            rock=Counter(tuple(original.get_at((x,y))) for x in range(original.get_width())
                         for y in range(original.get_height()) if original.get_at((x,y)).a)
            dark=min(rock,key=lambda c:sum(c[:3]))
            for points in (((21,96),(18,108),(20,118)),((53,112),(57,126),(55,136))):
                pygame.draw.lines(image,dark,False,points,1)
        for x in range(image.get_width()):
            for y in range(image.get_height()):
                wx,wy=p['x']+x,top+y;color=image.get_at((x,y))
                if not color.a:continue
                if 0<=wx<solid.get_size()[0] and 0<=wy<solid.get_size()[1] and solid.get_at((wx,wy)):
                    image.set_at((x,y),(0,0,0,0))
                elif wy>=192:
                    image.set_at((x,y),(round(color.r*.72),round(color.g*.84),round(color.b*.88),color.a))
        old=dict(p)
        if karst:old['x']+=inset
        p.update(asset=save(image,folder/'props'/f'{Path(p["asset"]).stem}_foundation_{old_bottom}.png',records),bottom=270)
        changes.append({'submerged_foundation':{'before':old,'after':dict(p)}})


def build(level, manifest, details):
    path = ROOT/level['map']
    backup = BASE/path.name
    if not backup.exists(): write_json(backup, load(path))
    original = load(backup)
    data = json.loads(json.dumps(original))
    region = level['id']
    region_root = Path(data['sky']['morning']).parents[2]
    folder = ROOT/region_root/'depth'
    records, changes = [], []
    backgrounds = {phase: split_sky(source, folder, phase, records) for phase, source in data['sky'].items()}
    stable_landscape_geometry(backgrounds)
    # Tiny artificial dirt pads on Banago's pier become matching concrete deck.
    if region == 'level_02':
        for tile in data['tiles']:
            if tile['y'] == data['ground_y'] and tile['x'] in (560,720) and '/top_' in tile['asset']:
                tile['asset'] = (region_root/'enhanced/tiles/deck_00.png').as_posix()
        data['tiles']=[tile for tile in data['tiles'] if not (tile['x'] in (560,720) and '/ground_' in tile['asset'])]
        for p in data['props']:
            if 'palm_' in p['asset']:
                changes.append({'moved_port_palm_to_soil':{'before':p['x'],'after':208}})
                p['x']=208
        for p in details.get(region,[]):
            if p['x']==367 and 'crate' in p['asset']:
                p['x'],p['bottom']=392,176
    if region=='level_03':
        # The old sparse lily icon reads as loose purple blocks; retain the
        # existing enhanced lily pads already placed in this fishing pool.
        details[region]=[p for p in details.get(region,[]) if '/props/lily.png' not in p['asset']]
    if region=='final_boss':
        # Visual footing for the existing fixed-position angler. This adds no
        # movement/collision rules and leaves the final fishing zone unchanged.
        for x in (208,256):
            for y in range(data['ground_y'],256,16):
                data['tiles'].append({'x':x,'y':y,'asset':(region_root/'enhanced/tiles/support_00.png').as_posix(),'animated':False})
        for x in range(208,272,16):
            data['tiles'].append({'x':x,'y':data['ground_y'],'asset':(region_root/'enhanced/tiles'/f'deck_{x//16%3:02}.png').as_posix(),'animated':False})
    for p in data['props']+details.get(region,[]):
        if p['bottom']>=230 and not any(word in p['asset'] for word in ('buoy','boat')):
            p['bottom']=270+footprint(png(p['asset']))[2]
    repair_scenic_layout(data,details,folder,region_root,region,records,changes)
    tidy_scenic_layout(data,details,region,changes)
    surface = kind_map(data)
    data['props'] = repair_props(data['props'], surface, data['ground_y'], changes)
    details[region] = repair_props(details.get(region,[]), surface, data['ground_y'], changes)
    boats = [p for p in data['props'] if 'boat_' in p['asset']]
    for p in boats:
        p['bottom'] = data['ground_y'] + 28
        width = png(p['asset']).get_width()
        removed = [t for t in data['tiles'] if 'support_' in t['asset'] and
                   t['x'] < p['x']+width and t['x']+16 > p['x']]
        data['tiles'] = [t for t in data['tiles'] if t not in removed]
        changes.append({'boat_waterline': dict(p), 'removed_support_tiles': len(removed)})
    tile_cells = {(t['x']//16,t['y']//16) for t in data['tiles'] if '/ground_' in t['asset']}
    shore_assets = {}
    for tile in data['tiles']:
        if '/ground_' not in tile['asset']: continue
        cx,cy = tile['x']//16,tile['y']//16
        side = 'left' if (cx-1,cy) not in tile_cells else 'right' if (cx+1,cy) not in tile_cells else None
        if side is None: continue
        key = tile['asset'],side
        if key not in shore_assets:
            image = png(tile['asset'])
            for y in range(16):
                cut = 1 + (y//4 + cy) % 3
                for x in range(cut): image.set_at((x if side=='left' else 15-x,y),(0,0,0,0))
            shore_assets[key] = save(image,folder/'tiles'/f'ground_shore_{side}_{Path(tile["asset"]).stem}.png',records)
        tile['asset'] = shore_assets[key]
    complete_submerged_foundations(data,folder,records,changes)
    deco = detail_assets(folder,region_root,region,records)
    clips = animations({p['asset'] for p in data['props']+details.get(region,[])},folder,records)
    data['environment_depth'] = {'backgrounds': backgrounds, 'parallax': {'clouds': .04,'far': .12,'mid': .23,'near': .36},
                                 'decorations': deco, 'animations': clips}
    assert all(data.get(key) == original.get(key) for key in INVARIANTS)
    write_json(path,data)
    manifest['regions'][region] = {'map':level['map'],'original_map':backup.relative_to(ROOT).as_posix(),
        'native_assets':records,'placement_repairs':changes,'preserved':{key:data.get(key) for key in INVARIANTS}}
    print(region, len(records),'native assets;',len(changes),'placement repairs')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--region',default='level_01');parser.add_argument('--all',action='store_true')
    args=parser.parse_args()
    pygame.display.init();pygame.display.set_mode((1,1))
    BASE.mkdir(parents=True,exist_ok=True)
    original_details=BASE/'island_details.json'
    if not original_details.exists(): write_json(original_details,load(ROOT/'data/island_details.json'))
    details=load(ROOT/'data/island_details.json')
    originals=load(original_details)
    manifest=load(MANIFEST) if MANIFEST.exists() else {'revision':'environment_depth_v5','python_pygame_only':True,'regions':{}}
    manifest['revision']='environment_depth_v7'
    try:
        for level in load(ROOT/'data/levels.json'):
            if args.all or level['id']==args.region:
                details[level['id']]=originals.get(level['id'],[])
                build(level,manifest,details)
        write_json(ROOT/'data/island_details.json',details)
        write_json(MANIFEST,manifest)
    finally: pygame.quit()


if __name__=='__main__':main()
