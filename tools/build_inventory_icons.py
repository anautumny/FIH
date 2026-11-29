"""Fit enhanced Bag/Index designs to FIH's native UI pixel grid and palette."""
from collections import Counter
import json
import os
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame


def main():
    folder=ROOT/'artwork/source/inventory_icons'
    sources=json.loads((folder/'generated_sources.json').read_text(encoding='utf-8'))
    originals=json.loads((ROOT/'artwork/source/fish_expansion/fish_before_expansion.json').read_text(encoding='utf-8'))
    pygame.display.init();pygame.display.set_mode((1,1))
    try:
        palette=set()
        for f in originals:
            source=pygame.image.load(str(ROOT/f['sprite']))
            palette.update(tuple(source.get_at((x,y)))[:3] for x in range(32) for y in range(16) if source.get_at((x,y)).a)
        palette=sorted(palette)
        manifest=json.loads((ROOT/'asset_manifest.json').read_text(encoding='utf-8'))
        entries=[]
        for record in sources['entries']:
            archived=folder/(record['id']+'-source.png')
            if not archived.exists():shutil.copy2(record['source'],archived)
            source=pygame.image.load(str(archived)).convert_alpha()
            bounds=source.get_bounding_rect(min_alpha=128)
            if not bounds.width or not bounds.height:raise ValueError('Empty UI icon')
            crop=source.subsurface(bounds);ratio=min(14/crop.get_width(),14/crop.get_height())
            size=(max(1,round(crop.get_width()*ratio)),max(1,round(crop.get_height()*ratio)))
            native=pygame.Surface((16,16),pygame.SRCALPHA)
            native.blit(pygame.transform.scale(crop,size),((16-size[0])//2,(16-size[1])//2))
            for x in range(16):
                for y in range(16):
                    c=native.get_at((x,y))
                    native.set_at((x,y),(0,0,0,0) if c.a<128 else
                        (*min(palette,key=lambda p:sum((a-b)**2 for a,b in zip(c[:3],p))),255))
            common=[c for c,n in Counter(tuple(native.get_at((x,y))) for x in range(16) for y in range(16) if native.get_at((x,y)).a).most_common(8)]
            for x in range(16):
                for y in range(16):
                    c=native.get_at((x,y))
                    if c.a:native.set_at((x,y),min(common,key=lambda p:sum((a-b)**2 for a,b in zip(c[:3],p[:3]))))
            sprite=f'assets/ui/icons/{record["id"]}.png'
            pygame.image.save(native,str(ROOT/sprite));manifest[sprite]={'size':[16,16],'mode':'RGBA'}
            entries.append({'sprite':sprite,'size':[16,16],'source':archived.relative_to(ROOT).as_posix(),'original':record['reference']})
        (ROOT/'asset_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
        (ROOT/'inventory_icons_manifest.json').write_text(json.dumps({'icons':entries,'generation_records':(folder/'generated_sources.json').relative_to(ROOT).as_posix()},indent=2)+'\n',encoding='utf-8')
        print('Two enhanced 16x16 UI icons integrated; original icons preserved.')
    finally:pygame.quit()


if __name__=='__main__':main()
