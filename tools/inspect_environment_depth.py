"""Actual engine walk-through with UI hidden only for environment inspection.

Pygame renders every frame; Python stdlib writes an animated PNG preview.
All profiles are isolated, unsaved visual fixtures. Normal game UI is untouched.
"""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import time
from unittest.mock import patch
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def animated_png(path,frames,size,fps=15):
    def chunk(kind,data):
        return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    width,height=size
    with path.open('wb') as stream:
        stream.write(b'\x89PNG\r\n\x1a\n')
        stream.write(chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,6,0,0,0)))
        stream.write(chunk(b'acTL',struct.pack('>II',len(frames),0)))
        sequence=0
        for index,raw in enumerate(frames):
            stream.write(chunk(b'fcTL',struct.pack('>IIIIIHHBB',sequence,width,height,0,0,1,fps,0,0)));sequence+=1
            stride=width*4
            payload=zlib.compress(b''.join(b'\0'+raw[y*stride:(y+1)*stride] for y in range(height)),6)
            if index==0:stream.write(chunk(b'IDAT',payload))
            else:
                stream.write(chunk(b'fdAT',struct.pack('>I',sequence)+payload));sequence+=1
        stream.write(chunk(b'IEND',b''))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--region',default='level_01');parser.add_argument('--visible',action='store_true')
    parser.add_argument('--output',type=Path,default=ROOT/'artifacts/environment-depth/balaring')
    args=parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
    if not args.visible:os.environ['SDL_VIDEODRIVER']='dummy'
    os.environ['SDL_AUDIODRIVER']='dummy'
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.harbor import HarborState
    from fih.screens.abyss import AbyssState
    from tools.legendary_fixture import prepared_progress
    args.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(audio_enabled=False,window_size=(960,540),save_path=Path(directory)/'progress.json'))
        try:
            p=app.progress=prepared_progress(app.data,args.region)
            p.time_minutes=720
            for seed in range(500):
                p.weather_seed=seed
                from fih.time import WorldClock
                if WorldClock(p).weather=='clear':break
            app.states.reset(AbyssState(app) if args.region=='final_boss' else HarborState(app))
            shore=app.states.current
            shore.player.x=p.player_x=app.world.map['spawn'][0]
            frames,samples=[],[]
            keys=defaultdict(bool)
            def draw():
                app.world.draw(app.canvas,shore.elapsed,shore.camera,shore.player,shore.scene_phase,clock=shore.environment_clock)
                if args.visible:
                    pygame.transform.scale(app.canvas,app.window.get_size(),app.window)
                    pygame.display.flip()
            with patch('pygame.key.get_pressed',return_value=keys):
                for frame in range(600):
                    pygame.event.pump()
                    keys[pygame.K_d]=args.region!='final_boss'
                    start=time.perf_counter();app.states.update(1/60);draw()
                    samples.append((time.perf_counter()-start)*1000)
                    if frame%4==0:frames.append(pygame.image.tobytes(app.canvas,'RGBA'))
                    if frame in (0,299,599):pygame.image.save(app.canvas,str(args.output/f'walk-{frame:03}.png'))
            animated_png(args.output/'walkthrough.apng',frames,(480,270))
            keys.clear()
            captures=[]
            for name,day,minutes in (('day',1,720),('sunset',11,1110),('night',16,1260)):
                p.day,p.time_minutes=day,minutes
                # Clear inspection lighting makes placement/reflection review
                # reliable; the separate weather verifier covers all six types.
                for seed in range(500):
                    p.weather_seed=seed
                    if shore.time.weather=='clear':break
                for label,x in (('village',app.world.map['spawn'][0]+160),('shore',app.world.map['walk_bounds'][1]-45)):
                    low,high=app.world.map['walk_bounds']
                    shore.player.x=p.player_x=max(low,min(high,x))
                    shore.camera=app.world.camera_for(shore.player.x)
                    draw();filename=f'{name}-{label}.png'
                    pygame.image.save(app.canvas,str(args.output/filename));captures.append(filename)
            assert not app.config.save_path.exists()
            report={'region':args.region,'engine':'GameApp / HarborWorld / actual player updates',
                'driver':pygame.display.get_driver(),'ui_hidden_only_in_preview':True,'frames':600,
                'animation_fps':15,'internal_size':[480,270],'mean_ms':round(sum(samples)/len(samples),3),
                'max_ms':round(max(samples),3),'p95_ms':round(sorted(samples)[int(len(samples)*.95)],3),
                'first_frame_ms':round(samples[0],3),'peak_frame_index':samples.index(max(samples)),
                'temporary_unsaved_profile':True,'captures':captures}
            (args.output/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            print(json.dumps(report))
        finally:app.close()


if __name__=='__main__':main()
