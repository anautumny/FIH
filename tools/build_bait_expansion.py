"""Integrate six generated bait designs at the original native pixel density."""
from collections import Counter
import json
import os
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame

BAITS=(('rice_grain','Rice Grains',6,2,0,1),('crab_meat','Crab Meat',30,5,10,2),
       ('seaweed','Seaweed',18,3,2,2),('sand_flea','Sand Flea',42,8,10,3),
       ('caddis_larva','Caddis Larva',65,10,12,4),('deep_chum','Deep Chum',110,5,22,5))


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


def main():
    folder=ROOT/'artwork/source/bait_expansion'
    folder.mkdir(parents=True,exist_ok=True)
    original_path=folder/'baits_before_expansion.json'
    if not original_path.exists():shutil.copy2(ROOT/'data/baits.json',original_path)
    originals=json.loads(original_path.read_text(encoding='utf-8'))
    sources=json.loads((folder/'generated_sources.json').read_text(encoding='utf-8'))
    pygame.display.init();pygame.display.set_mode((1,1))
    palette=set()
    for bait in originals:
        image=pygame.image.load(str(ROOT/bait['sprite']))
        palette.update(tuple(image.get_at((x,y)))[:3] for x in range(16) for y in range(16) if image.get_at((x,y)).a)
    palette=sorted(palette)
    records=[]
    catalog=list(originals)
    manifest=json.loads((ROOT/'asset_manifest.json').read_text(encoding='utf-8'))
    try:
        for id,name,price,lure,luck,level in BAITS:
            source=next(source for source in sources['entries'] if source['id']==id)
            archived=folder/(id+'-source.png')
            if not archived.exists():shutil.copy2(source['source'],archived)
            image=pygame.image.load(str(archived)).convert_alpha()
            bounds=image.get_bounding_rect(min_alpha=128)
            if not bounds.width or not bounds.height:raise ValueError('Empty bait sprite: '+id)
            crop=image.subsurface(bounds)
            factor=min(14/crop.get_width(),14/crop.get_height())
            size=(max(1,round(crop.get_width()*factor)),max(1,round(crop.get_height()*factor)))
            native=pygame.Surface((16,16),pygame.SRCALPHA)
            native.blit(pygame.transform.scale(crop,size),((16-size[0])//2,(16-size[1])//2))
            for x in range(16):
                for y in range(16):
                    color=native.get_at((x,y))
                    native.set_at((x,y),(0,0,0,0) if color.a<128 else
                        (*min(palette,key=lambda p:sum((a-b)**2 for a,b in zip(color[:3],p))),255))
            common=[color for color,count in Counter(tuple(native.get_at((x,y))) for x in range(16) for y in range(16) if native.get_at((x,y)).a).most_common(8)]
            for x in range(16):
                for y in range(16):
                    color=native.get_at((x,y))
                    if color.a:native.set_at((x,y),min(common,key=lambda p:sum((a-b)**2 for a,b in zip(color[:3],p[:3]))))
            sprite=f'assets/baits/{id}.png'
            pygame.image.save(native,str(ROOT/sprite))
            catalog.append({'id':id,'name':name,'price_gold':price,'lure_speed_bonus_pct':lure,
                'universal_luck_bonus_pct':luck,'preferred_luck_bonus_pct':200,
                'available_from_level':level,'sprite':sprite,'consumption':'on_bite'})
            manifest[sprite]={'size':[16,16],'mode':'RGBA'}
            records.append({'id':id,'sprite':sprite,'size':[16,16],
                'source':archived.relative_to(ROOT).as_posix(),'generator':'OpenAI built-in image_gen'})
        catalog.sort(key=lambda bait:(bait['available_from_level'],bait['price_gold']))
        write(ROOT/'data/baits.json',catalog)
        write(ROOT/'asset_manifest.json',manifest)
        write(ROOT/'bait_expansion_manifest.json',{'total':len(catalog),'new_sprites':records,
            'generation_records':(folder/'generated_sources.json').relative_to(ROOT).as_posix(),
            'original_catalog':original_path.relative_to(ROOT).as_posix()})
        print(f'{len(catalog)} baits; six native transparent 16x16 sprites integrated.')
    finally:pygame.quit()


if __name__=='__main__':main()
