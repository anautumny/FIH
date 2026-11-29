"""Package the generated mascot as nearest-neighbor PNG/Windows ICO assets."""
from io import BytesIO
from pathlib import Path
import os
import struct

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT','1')
import pygame

ROOT=Path(__file__).resolve().parents[1]
SIZES=(16,24,32,48,64,128,256)


def main():
    source=pygame.image.load(str(ROOT/'artwork/source/app_icon/fih-icon-generated.png'))
    folder=ROOT/'assets/app';folder.mkdir(parents=True,exist_ok=True)
    image=pygame.transform.scale(source,(256,256))
    pygame.image.save(image,str(folder/'fih-icon.png'))
    blobs=[]
    for size in SIZES:
        stream=BytesIO()
        pygame.image.save(pygame.transform.scale(source,(size,size)),stream,'icon.png')
        blobs.append(stream.getvalue())
    offset=6+16*len(blobs)
    entries=[]
    for size,blob in zip(SIZES,blobs):
        entries.append(struct.pack('<BBBBHHII',size%256,size%256,0,0,1,32,len(blob),offset))
        offset+=len(blob)
    (folder/'fih.ico').write_bytes(struct.pack('<HHH',0,1,len(blobs))+b''.join(entries)+b''.join(blobs))
    print('Prepared 256px PNG and seven-size transparent Windows icon.')


if __name__=='__main__':main()
