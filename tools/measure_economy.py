"""Seeded financial pacing samples using real bite/sale/purchase rules.

Assume successful regular reels, no bait, sell every catch, buy local rods in
order, alternate day/night, and win each boss after its gates. No real-time
duration or human skill is simulated. No save file is written.
"""
import argparse
import copy
import json
from pathlib import Path
import random
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from fishing_rules import roll_bite
from fih.assets import AssetManager
from fih.data import GameData
from fih.economy import Economy
from fih.progression import Progression
from fih.save import Progress


def sample(data,seed):
    p=Progress(weather_seed=seed)
    economy=Economy(data,p,lambda _:True)
    progression=Progression(data,p,lambda _:True)
    rng=random.Random(seed)
    records=[]
    for region in list(data.levels)[:5]:
        p.current_region=region
        local=[f for f in data.regional_fish(region) if f['kind']=='regular']
        shop=sorted((r for r in data.rods.values() if r['level_id']==region and r['obtain']=='shop'),key=lambda r:r['tier'])
        purchases=[]
        for catches in range(601):
            for rod in shop:
                if rod['id'] not in p.owned_rods and economy.rod_purchase_issue(rod['id']) is None:
                    economy.buy_rod(rod['id'])
                    purchases.append({'rod':rod['id'],'after_catches':catches})
            if all(f['id'] in p.discoveries for f in local) and all(r['id'] in p.owned_rods for r in shop):break
            rod=data.rods[p.equipped_rod]
            available=[f for f in local if f['weight_min_kg']<=rod['max_kg']]
            if not available:raise AssertionError('No affordable catch route: '+region)
            target=next((f for f in available if f['id'] not in p.discoveries),available[0])
            result=roll_bite(data.fish.values(),rod,None,region,target['spot_id'],
                             'day' if catches%2 else 'night',p.discoveries,p.duplicate_streak,rng)
            if result is None:raise AssertionError('Empty fishing pool: '+region)
            species=result['fish_id']
            p.duplicate_streak=p.duplicate_streak+1 if species in p.discoveries else 0
            p.discoveries[species]=p.discoveries.get(species,0)+1
            p.inventory_fish.append({'fish_id':species,'weight_kg':result['weight_kg']})
            economy.sell()
        else:raise AssertionError('Economy stalled: '+region)
        boss=data.levels[region]['boss_id']
        economy.equip_rod(data.fish[boss]['required_rod_id'])
        progression.capture_boss(boss)
        records.append({'region':region,'successful_catches':catches,'purchases':purchases,'exit_gold':p.gold})
    return records


def measure(data,runs):
    records=[sample(data,733+seed) for seed in range(runs)]
    medians=[statistics.median(run[index]['successful_catches'] for run in records) for index in range(5)]
    return {'median_successful_catches_by_island':medians,
            'p90_successful_catches_by_island':[sorted(run[i]['successful_catches'] for run in records)[min(runs-1,int(runs*.9))] for i in range(5)],
            'median_total_successful_catches':statistics.median(sum(row['successful_catches'] for row in run) for run in records),
            'first_seed_journey':records[0]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs',type=int,default=100)
    parser.add_argument('--before',type=Path)
    parser.add_argument('--output',type=Path,default=ROOT/'artifacts/economy-balance/pacing.json')
    args=parser.parse_args()
    if args.runs<1:parser.error('--runs must be positive')
    data=GameData(AssetManager())
    report={'runs':args.runs,'assumptions':__doc__,'after':measure(data,args.runs)}
    if args.before:
        before=copy.deepcopy(data)
        original=json.loads(args.before.read_text(encoding='utf-8'))
        for rod in original:before.rods[rod['id']]['price_gold']=rod['price_gold']
        report['before']=measure(before,args.runs)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:v if k=='runs' else {key:value for key,value in v.items() if key!='first_seed_journey'} for k,v in report.items() if k!='assumptions'},indent=2))


if __name__=='__main__':main()
