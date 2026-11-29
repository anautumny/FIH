"""Native global novelty catches; preserve sources and all existing artwork."""
from collections import Counter
import json
import os
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')


def main():
    folder=ROOT/'artwork/source/global_catches'
    sources=json.loads((folder/'generated_sources.json').read_text(encoding='utf-8'))
    fish=json.loads((ROOT/'data/fish.json').read_text(encoding='utf-8'))
    original=json.loads((ROOT/'artwork/source/fish_expansion/fish_before_expansion.json').read_text(encoding='utf-8'))
    base=dict(next(f for f in fish if f['id']=='matt_tilapia'))
    base.update(level_id='global',island='Any island',spot_id='any',global_catch=True,
        weight_min_kg=.3,weight_max_kg=2.8,kind='secret',rarity='secret',difficulty=4,
        progress_speed_penalty_pct=45,swim_speed_px_s=42,direction_change_seconds=.9,
        movement_pattern='zigzag',min_sell_gold=180,sell_gold_per_kg=120,
        id='cennejay_ray',name='Cennejay Ray',sprite='assets/fish/global/cennejay_ray.png',
        discovery_hint="A moon-shaped grin slips between every island's quiet tides.")
    trash=dict(base)
    trash.update(id='brep_ni_raffy',name='Brep ni Raffy',kind='trash',rarity='trash',
        weight_min_kg=.1,weight_max_kg=.6,difficulty=1,progress_speed_penalty_pct=0,
        swim_speed_px_s=12,direction_change_seconds=1.8,movement_pattern='hover',
        fixed_bite_chance=.005,min_sell_gold=1,sell_gold_per_kg=5,
        sprite='assets/fish/global/brep_ni_raffy.png',
        discovery_hint='A suspicious pair of shorts has taken the scenic route through every island.')
    profiles=[base,trash]
    pygame.display.init();pygame.display.set_mode((1,1))
    try:
        palette=set()
        for f in original:
            image=pygame.image.load(str(ROOT/f['sprite']))
            palette.update(tuple(image.get_at((x,y)))[:3] for x in range(32) for y in range(16) if image.get_at((x,y)).a)
        palette=sorted(palette)
        manifest=json.loads((ROOT/'asset_manifest.json').read_text(encoding='utf-8'))
        records=[]
        for profile in profiles:
            source=next(source for source in sources['entries'] if source['id']==profile['id'])
            archived=folder/(profile['id']+'-source.png')
            if not archived.exists():shutil.copy2(source['source'],archived)
            image=pygame.image.load(str(archived)).convert_alpha()
            bounds=image.get_bounding_rect(min_alpha=128)
            if not bounds.width or not bounds.height:raise ValueError('Empty novelty image')
            crop=image.subsurface(bounds);scale=min(28/crop.get_width(),14/crop.get_height())
            size=(max(1,round(crop.get_width()*scale)),max(1,round(crop.get_height()*scale)))
            native=pygame.Surface((32,16),pygame.SRCALPHA)
            native.blit(pygame.transform.scale(crop,size),((32-size[0])//2,(16-size[1])//2))
            for x in range(32):
                for y in range(16):
                    c=native.get_at((x,y))
                    native.set_at((x,y),(0,0,0,0) if c.a<128 else
                        (*min(palette,key=lambda p:sum((a-b)**2 for a,b in zip(c[:3],p))),255))
            common=[c for c,n in Counter(tuple(native.get_at((x,y))) for x in range(32) for y in range(16) if native.get_at((x,y)).a).most_common(9)]
            for x in range(32):
                for y in range(16):
                    c=native.get_at((x,y))
                    if c.a:native.set_at((x,y),min(common,key=lambda p:sum((a-b)**2 for a,b in zip(c[:3],p[:3]))))
            destination=ROOT/profile['sprite'];destination.parent.mkdir(parents=True,exist_ok=True)
            pygame.image.save(native,str(destination))
            manifest[profile['sprite']]={'size':[32,16],'mode':'RGBA'}
            records.append({'id':profile['id'],'sprite':profile['sprite'],'size':[32,16],
                            'source':archived.relative_to(ROOT).as_posix()})
        write(ROOT/'data/global_catches.json',profiles)
        write(ROOT/'data/fish.json',[f for f in fish if f['id'] not in {p['id'] for p in profiles}]+profiles)
        write(ROOT/'asset_manifest.json',manifest)
        write(ROOT/'global_catch_manifest.json',{'sprites':records,'global_regions':'All five islands and the active Abyss fishing shore',
            'required_for_progress':False,'index_visibility':'Only after catching',
            'generation_records':(folder/'generated_sources.json').relative_to(ROOT).as_posix()})
        print('Global catches integrated: Cennejay Ray (Secret, 0.12%) and Brep ni Raffy (Trash, 0.50%).')
    finally:pygame.quit()


if __name__=='__main__':main()
