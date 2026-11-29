"""Build native fish sprites and the RAFFISHING catalog from preserved sources."""
from collections import Counter
import json
import os
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame

# id, name, rarity, kg min/max, bait, season, weather, time, penalty, clue
REGIONAL=(
 [('mullet','Mullet','common',.4,1.8,'bread','summer','clear','day',0,'A blunt silver nose follows crumbs where the village meets the tide.'),
  ('mudskipper','Mudskipper','common',.1,.8,'worm','spring','drizzle','day',0,'Two watchful eyes peek above muddy shallows after a gentle shower.'),
  ('milkfish','Milkfish','uncommon',3,6,'bread','summer','cloudy','day',8,'A bright forked tail cuts through sheltered water, searching for soft scraps.')],
 [('needlefish','Needlefish','uncommon',10,22,'shrimp','summer','clear','day',12,'A thin silver spear skims the port surface after small drifting prey.'),
  ('parrotfish','Parrotfish','uncommon',28,42,'shrimp','spring','cloudy','day',5,'A blunt beak nibbles around the reef while cargo ships rest nearby.'),
  ('triggerfish','Triggerfish','rare',48,64,'minnow','autumn','storm','day',25,'A diamond-shaped reef defender stirs when the trading waters grow rough.'),
  ('blue_tang','Blue Tang','epic',75,92,'squid','summer','clear','day',20,'A small blue flash disappears behind coral whenever the water brightens.')],
 [('rabbitfish','Rabbitfish','common',60,90,'bread','spring','clear','day',0,'A pale grazing school lingers near the quiet shoreline and fallen leaves.'),
  ('spotted_goby','Spotted Goby','uncommon',85,115,'worm','autumn','fog','day',5,'Brown spots vanish against sandy rock when a mist rolls across the huts.'),
  ('threadfin','Threadfin','rare',130,170,'shrimp','summer','drizzle','night',22,'Long feelers search the wet sand beneath a darkening coastal sky.'),
  ('silver_pompano','Silver Pompano','rare',175,210,'minnow','spring','cloudy','day',20,'A broad silver flank turns quietly between the limestone shadows.'),
  ('reef_wrasse','Reef Wrasse','epic',230,285,'squid','winter','storm','night',35,'Muted bands weave through the deeper reef when the calm shore turns restless.')],
 [('brook_trout','Brook Trout','common',220,300,'worm','spring','drizzle','day',5,'Pale spots follow cool rivulets down from the wooded mountain slopes.'),
  ('mountain_loach','Mountain Loach','common',180,240,'worm','autumn','cloudy','day',0,'Short whiskers sweep the stones beneath the stream, rarely leaving shelter.'),
  ('river_catfish','River Catfish','uncommon',350,440,'minnow','summer','drizzle','night',15,'A broad brown head noses through the riverbed after the lodge lights fade.'),
  ('mahseer','Mahseer','rare',475,575,'shrimp','summer','storm','day',28,'A bronze river runner tests the strong current below a rain-fed cascade.'),
  ('rainbow_dace','Rainbow Dace','rare',550,650,'glow_worm','spring','fog','day',18,'One quiet stripe catches the mountain light before slipping under the mist.'),
  ('stone_carp','Stone Carp','epic',720,835,'mystic_bait','winter','clear','day',40,'A heavy stone-grey body waits in the coldest clear mountain pool.')],
 [('glass_eel','Glass Eel','common',650,830,'worm','winter','fog','night',10,'A pale ribbon slips between the old pillars whenever the coast turns hazy.'),
  ('gloom_grouper','Gloom Grouper','uncommon',850,1150,'minnow','autumn','cloudy','night',20,'A wide mouth waits beneath the broken masonry for wandering smaller prey.'),
  ('dusk_stingray','Dusk Stingray','rare',1350,1750,'squid','summer','storm','night',38,'A dark diamond passes under the ruined dock as rough weather closes in.'),
  ('lantern_smelt','Lantern Smelt','uncommon',1000,1300,'glow_worm','winter','clear','night',8,'Two faint lights drift together below the abandoned coastal landmarks.'),
  ('ghost_moray','Ghost Moray','rare',1700,2050,'squid','autumn','fog','night',42,'An ivory jaw opens briefly in the gaps between submerged arch stones.'),
  ('ruin_coelacanth','Ruin Coelacanth','epic',1950,2350,'mystic_bait','winter','thunder','night',52,'Ancient lobed fins stir under the ruins when a flash lights the coast.'),
  ('night_oarfish','Night Oarfish','epic',2250,2475,'glow_worm','autumn','storm','night',55,'A long fin crest traces the deepest old channel after the horizon darkens.')]
)
SECRETS=(('matt_tilapia','Matt-tilapia',.3,4.5),
 ('gerald_gulp','Gerald Gulp-a-Lot',5,35),
 ('raffy_puffamos','Raffy Puffamos',50,180),
 ('karl_chonkuello','Karl Chonkuello',140,540),
 ('sir_raffishington','Sir Raffishington',400,1600))
NEW_BAIT_PREFERENCES={
 'mullet':'rice_grain','milkfish':'rice_grain',
 'needlefish':'crab_meat','triggerfish':'crab_meat','parrotfish':'seaweed','blue_tang':'seaweed',
 'rabbitfish':'seaweed','spotted_goby':'sand_flea','threadfin':'sand_flea','silver_pompano':'sand_flea','reef_wrasse':'crab_meat',
 'brook_trout':'caddis_larva','mountain_loach':'caddis_larva','mahseer':'caddis_larva','rainbow_dace':'caddis_larva',
 'gloom_grouper':'deep_chum','dusk_stingray':'deep_chum','ghost_moray':'deep_chum','ruin_coelacanth':'deep_chum'}


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


def main():
    folder=ROOT/'artwork/source/fish_expansion';folder.mkdir(parents=True,exist_ok=True)
    original_path=folder/'fish_before_expansion.json'
    if not original_path.exists():shutil.copy2(ROOT/'data/fish.json',original_path)
    original=json.loads(original_path.read_text(encoding='utf-8'))
    sources=json.loads((folder/'generated_sources.json').read_text(encoding='utf-8'))
    pygame.display.init();pygame.display.set_mode((1,1))
    palette=set()
    for f in original:
        im=pygame.image.load(str(ROOT/f['sprite']))
        palette.update(tuple(im.get_at((x,y)))[:3] for x in range(im.get_width()) for y in range(im.get_height()) if im.get_at((x,y)).a)
    palette=sorted(palette)
    records=[]
    try:
        fish=[]
        for level_index,additions in enumerate(REGIONAL,1):
            region=f'level_{level_index:02}'
            local=[dict(f) for f in original if f['level_id']==region]
            for f in local:
                if not f['sellable']:continue
                reference=max(f['min_sell_gold'],(f['weight_min_kg']+f['weight_max_kg'])/2*f['sell_gold_per_kg'])
                floor=max(1,round(reference*.7));ceiling=round(reference*1.3)
                f['min_sell_gold']=floor
                f['sell_gold_per_kg']=round((ceiling-floor)/(f['weight_max_kg']-f['weight_min_kg']),4)
            templates={f['rarity']:f for f in local if f['kind']=='regular'}
            new=[]
            for spec in additions:
                id,name,rarity,lo,hi,bait,season,weather,period,penalty,clue=spec
                base=dict(templates.get(rarity,templates['common']))
                reference=max(base['min_sell_gold'],base['min_sell_gold']+(base['weight_max_kg']-base['weight_min_kg'])/2*base['sell_gold_per_kg'])
                floor=round(reference*.7)
                base.update(id=id,name=name,rarity=rarity,kind='regular',time='any',weight_min_kg=lo,weight_max_kg=hi,
                    preferred_bait=NEW_BAIT_PREFERENCES.get(id,bait),base_bite_weight={'common':20,'uncommon':18,'rare':10,'epic':5}[rarity],
                    min_sell_gold=floor,sell_gold_per_kg=round(reference*.6/(hi-lo),4),
                    preferred_season=season,preferred_weather=weather,preferred_time=period,
                    progress_speed_penalty_pct=penalty,discovery_hint=clue,expansion=True,
                    movement_pattern={'common':'smooth','uncommon':'hover','rare':'zigzag','epic':'dart'}[rarity],
                    sprite=f'assets/fish/{region}/{id}.png')
                new.append(base)
            regular=[f for f in local if f['kind']=='regular'];boss=[f for f in local if f['kind']!='regular']
            fish.extend(regular+new+boss)
            id,name,lo,hi=SECRETS[level_index-1]
            secret=dict(templates['epic'])
            reference=(180,900,2600,6000,15000)[level_index-1]
            secret.update(id=id,name=name,kind='secret',rarity='secret',time='any',weight_min_kg=lo,weight_max_kg=hi,
                preferred_bait='any',preferred_season='any',preferred_weather='any',preferred_time='any',fixed_bite_chance=.0012,
                base_bite_weight=.12,min_sell_gold=round(reference*.7),sell_gold_per_kg=round(reference*.6/(hi-lo),4),
                difficulty=5,progress_speed_penalty_pct=45+level_index*2,swim_speed_px_s=45+level_index*2,
                direction_change_seconds=.8,movement_pattern='dart',expansion=True,
                discovery_hint=f"An unlisted oddity slipped past the {secret['island']} paperwork.",
                sprite=f'assets/fish/{region}/{id}.png')
            fish.append(secret)
        fish.extend(dict(f) for f in original if f['level_id']=='final_boss')
        global_profiles=ROOT/'data/global_catches.json'
        if global_profiles.exists():fish.extend(json.loads(global_profiles.read_text(encoding='utf-8')))
        by_id={f['id']:f for f in fish}
        for source in sources['entries']:
            path=Path(source['source']);copy=folder/(source['id']+'-source.png')
            if not copy.exists():shutil.copy2(path,copy)
            image=pygame.image.load(str(copy)).convert_alpha()
            bounds=image.get_bounding_rect(min_alpha=128)
            if not bounds.width or not bounds.height:raise ValueError('Empty generated image '+source['id'])
            crop=image.subsurface(bounds)
            scale=min(28/crop.get_width(),14/crop.get_height())
            size=(max(1,round(crop.get_width()*scale)),max(1,round(crop.get_height()*scale)))
            reduced=pygame.transform.scale(crop,size)
            native=pygame.Surface((32,16),pygame.SRCALPHA)
            native.blit(reduced,((32-size[0])//2,(16-size[1])//2))
            for x in range(32):
                for y in range(16):
                    c=native.get_at((x,y))
                    if c.a<128:native.set_at((x,y),(0,0,0,0))
                    else:native.set_at((x,y),(*min(palette,key=lambda p:sum((a-b)**2 for a,b in zip(c[:3],p))),255))
            common=[c for c,n in Counter(tuple(native.get_at((x,y))) for x in range(32) for y in range(16) if native.get_at((x,y)).a).most_common(9)]
            for x in range(32):
                for y in range(16):
                    c=native.get_at((x,y))
                    if c.a:native.set_at((x,y),min(common,key=lambda p:sum((a-b)**2 for a,b in zip(c[:3],p[:3]))))
            destination=ROOT/by_id[source['id']]['sprite'];destination.parent.mkdir(parents=True,exist_ok=True)
            pygame.image.save(native,str(destination))
            records.append({'id':source['id'],'sprite':by_id[source['id']]['sprite'],'size':[32,16],
                'source':copy.relative_to(ROOT).as_posix(),'subject_prompt':source['subject'],'generator':'OpenAI built-in image_gen'})
        write(ROOT/'data/fish.json',fish)
        asset_manifest=json.loads((ROOT/'asset_manifest.json').read_text(encoding='utf-8'))
        for record in records:asset_manifest[record['sprite']]={'size':[32,16],'mode':'RGBA'}
        write(ROOT/'asset_manifest.json',asset_manifest)
        write(ROOT/'fish_expansion_manifest.json',{'revision':2,'regular_additions_by_island':[len(v) for v in REGIONAL],
            'indexed_total':sum(f['kind'] not in ('secret','trash') for f in fish),'secret_total':sum(f['kind']=='secret' for f in fish),
            'trash_total':sum(f['kind']=='trash' for f in fish),
            'secret_index_visibility':'Only after discovery; optional and excluded from completion counts.',
            'secret_fixed_bite_chance':.0012,
            'sprites':records,'original_catalog':original_path.relative_to(ROOT).as_posix(),
            'generation_prompts':'artwork/source/fish_expansion/prompts.json',
            'pricing':'Species base at minimum kg plus a fixed gold-per-kg premium; no shop-time rerolls.'})
        print(f'{len(fish)} catches: {sum(f["kind"] not in ("secret","trash") for f in fish)} required; {len(records)} regional sprites.')
    finally:pygame.quit()


if __name__=='__main__':main()
