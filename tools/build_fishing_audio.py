"""Reproducible soft shake notes and secret chimes; standard library only."""
from array import array
import json
import math
import random
from pathlib import Path
import sys
import wave

ROOT = Path(__file__).resolve().parents[1]
RATE = 44100


def voice_sample(voice,frequency,age,length):
    """Soft contrasting instruments, built offline rather than during a frame."""
    phase=math.tau*frequency*age
    if voice=='common':
        return (math.sin(phase)+.34*math.sin(phase*3)*math.exp(-age*35))*math.exp(-age*6/length)
    if voice=='uncommon':
        bubble=phase+math.tau*frequency*.003*(1-math.exp(-age*24))
        return (math.sin(bubble)+.08*math.sin(bubble*2))*math.exp(-age*3.5/length)
    if voice=='rare':
        return (math.sin(phase)+.35*math.sin(phase*2.76)*math.exp(-age*8))*math.exp(-age*2.2/length)
    if voice=='epic':
        # Rounded hollow chiptone: low harmonics only, no harsh square edges.
        return (math.sin(phase)-.24*math.sin(phase*3)+.08*math.sin(phase*5))*math.exp(-age*3/length)
    if voice=='legendary':
        return (math.sin(phase*.5)*.6+math.sin(phase)+.23*math.sin(phase*2.01))*math.exp(-age*1.7/length)
    if voice=='secret':
        shimmer=phase+.09*math.sin(math.tau*6*age)
        return (math.sin(shimmer)+.30*math.sin(phase*3.99)*math.exp(-age*4))*math.exp(-age*2/length)
    if voice=='trash':
        rubber=phase-math.tau*frequency*.016*(1-math.exp(-age*14))
        return (math.sin(rubber)+.28*math.sin(rubber*2))*math.exp(-age*4/length)
    return (math.sin(phase)+.12*math.sin(phase*2))*math.exp(-age*3/length)


def write_chime(path, notes, duration, peak=.28, voice=None):
    samples = array('h')
    for index in range(round(RATE * duration)):
        t = index / RATE
        value = 0.0
        for frequency, start, length, gain in notes:
            age = t - start
            if 0 <= age < length:
                attack = min(1.0, age / .018)
                release = min(1.0, (length - age) / .09)
                envelope = math.sin(attack * math.pi / 2)**2 * release**2
                value += gain * envelope * voice_sample(voice,frequency,age,length)
        tail=min(1.0,max(0.0,(duration-t-1/RATE)/.05))
        sample = round(max(-1, min(1, value * peak * tail)) * 32767)
        samples.extend((sample, sample))
    gain=min(1.0,.30*32767/max(1,max(abs(sample) for sample in samples)))
    if gain<1:
        samples=array('h',(round(sample*gain) for sample in samples))
    if sys.byteorder != 'little':
        samples.byteswap()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as stream:
        stream.setparams((2, 2, RATE, 0, 'NONE', 'not compressed'))
        stream.writeframes(samples.tobytes())


def write_snap(path):
    """Deterministic offline synthesis: short fibre snap and falling string."""
    noise=random.Random(804)
    samples=array('h')
    duration=.42
    for index in range(round(RATE*duration)):
        t=index/RATE
        attack=min(1,t/.003)
        release=min(1,(duration-t)/.06)
        transient=noise.uniform(-1,1)*math.exp(-t*80)*.45
        string=math.sin(math.tau*(320*t-180*t*t))*math.exp(-t*11)*.55
        sample=round((transient+string)*attack*release*.28*32767)
        samples.extend((sample,sample))
    if sys.byteorder!='little':samples.byteswap()
    path.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(path),'wb') as stream:
        stream.setparams((2,2,RATE,0,'NONE','not compressed'))
        stream.writeframes(samples.tobytes())


def rarity_records():
    # Distinct rhythm, register and contour, rather than transposed copies.
    motifs={
        'common': ([(0,0),(7,.16)],.54,261.626),
        'uncommon': ([(0,0),(4,.12),(12,.31)],.78,293.665),
        'rare': ([(7,0),(0,.12),(4,.24),(12,.4)],1.0,329.628),
        'epic': ([(0,0),(7,.09),(12,.18),(16,.34),(7,.5),(19,.63)],1.25,261.626),
        'legendary': ([(0,0),(4,0),(7,0),(12,.27),(7,.49),(16,.72),(19,.94)],1.65,220),
        'secret': ([(19,0),(12,.13),(7,.27),(0,.43),(16,.62),(24,.85),(19,1.05)],1.75,293.665),
        'trash': ([(4,0),(0,.17),(-5,.34)],.76,146.832),
    }
    for rarity,(motif,duration,root) in motifs.items():
        notes=[(root*2**(pitch/12),start,.34 if rarity in ('common','trash') else .5,
            .55 if rarity=='legendary' else .7) for pitch,start in motif]
        yield f'land_{rarity}',notes,duration,.27
        # Hook cues stay short; different note count and intervals signal rarity.
        hook={
            'common':[(0,0)], 'uncommon':[(0,0),(7,.1)],
            'rare':[(12,0),(4,.11),(7,.22)],
            'epic':[(0,0),(12,.08),(7,.16),(16,.26)],
            'legendary':[(0,0),(7,0),(12,.17),(19,.34)],
            'secret':[(19,0),(7,.12),(24,.29),(16,.43)],
            'trash':[(0,0),(-5,.12)],
        }[rarity]
        yield f'hook_{rarity}',[(root*2**(pitch/12),start,.28,.65) for pitch,start in hook],max(start for _,start in hook)+.3,.25


def main():
    manifest_path = ROOT / 'audio_manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    records = []
    for letter, semitones in zip('qwer', (0, 2, 4, 7)):
        root = 261.6256 * 2**(semitones / 12)
        for rating in ('perfect', 'good', 'early', 'late'):
            if rating == 'perfect':
                notes = [(root, 0, .36, .7), (root*1.5, .04, .32, .35), (root*2, .085, .28, .22)]
            elif rating == 'good':
                notes = [(root, 0, .36, .8), (root*1.5, .04, .28, .18)]
            elif rating == 'early':
                notes = [(root*.75, 0, .3, .7)]
            else:
                notes = [(root, 0, .23, .55), (root*.75, .075, .25, .45)]
            records.append((f'shake_{rating}_{letter}', notes, .4, .22))
    records.extend([
        ('secret_bite', [(392, 0, .5, .7), (523.251, .09, .48, .5), (783.991, .18, .45, .3)], .7, .28),
        ('secret_catch', [(261.626, 0, .7, .55), (392, .12, .65, .5),
                          (523.251, .24, .65, .5), (659.255, .36, .65, .35)], 1.08, .28),
    ])
    records.extend(rarity_records())
    ids = {record[0] for record in records} | {'escape_snap'}
    manifest['tracks'] = [track for track in manifest['tracks'] if track['id'] not in ids]
    for key, notes, duration, peak in records:
        relative = f'assets/audio/sfx/fishing/{key}.wav'
        voice=key.split('_',1)[1] if key.startswith(('hook_','land_')) else None
        write_chime(ROOT / relative, notes, duration, peak, voice=voice)
        manifest['tracks'].append({'id': key, 'path': relative, 'category': 'sfx',
            'title': key.replace('_', ' ').title(), 'loop': False, 'duration_seconds': duration,
            'sample_rate': RATE, 'channels': 2, 'volume': .65,
            **({'voice': voice} if voice else {})})
    relative='assets/audio/sfx/fishing/escape_snap.wav'
    write_snap(ROOT/relative)
    manifest['tracks'].append({'id':'escape_snap','path':relative,'category':'sfx',
        'title':'Soft Line Snap','loop':False,'duration_seconds':.42,
        'sample_rate':RATE,'channels':2,'volume':.65})
    manifest_path.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    print(f'Built {len(records)+1} soft fishing cues; original audio files preserved.')


if __name__ == '__main__':
    main()
