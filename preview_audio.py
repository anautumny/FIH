"""Browse and audition the actual audio assets."""
import pygame
from audio_manager import AudioManager

def main():
    pygame.mixer.pre_init(44100,-16,2,512)
    pygame.init()
    screen=pygame.display.set_mode((840,560)); pygame.display.set_caption('FIH - Audio preview')
    try: audio=AudioManager()
    except pygame.error as exc:
        pygame.quit(); raise SystemExit(f'Audio device unavailable: {exc}')
    cats=['music','ambience','sfx']; cat=0; selected=0; status='Choose a track and press Enter'; clock=pygame.time.Clock()
    title=pygame.font.SysFont('monospace',25,bold=True); font=pygame.font.SysFont('monospace',17)
    def text(s,x,y,color=(245,230,204),f=font):screen.blit(f.render(s,True,color),(x,y))
    running=True
    while running:
        items=[x for x in audio.tracks.values() if x['category']==cats[cat]]
        for e in pygame.event.get():
            if e.type==pygame.QUIT:running=False
            if e.type==pygame.KEYDOWN:
                if e.key==pygame.K_ESCAPE:running=False
                elif e.key in (pygame.K_LEFT,pygame.K_RIGHT):cat=(cat+(1 if e.key==pygame.K_RIGHT else -1))%3;selected=0;items=[x for x in audio.tracks.values() if x['category']==cats[cat]]
                elif e.key==pygame.K_UP:selected=(selected-1)%len(items)
                elif e.key==pygame.K_DOWN:selected=(selected+1)%len(items)
                elif e.key in (pygame.K_RETURN,pygame.K_SPACE):
                    item=items[selected]; key=item['id']
                    if cat==0:audio.play_music(key,True)
                    elif cat==1:audio.play_ambience(key)
                    else:audio.play_sfx(key)
                    status='Played: '+item['title']
                elif e.key==pygame.K_s:audio.stop();status='Stopped all audio'
                elif e.key in (pygame.K_EQUALS,pygame.K_PLUS,pygame.K_KP_PLUS):audio.set_volume(audio.master_volume+.1)
                elif e.key in (pygame.K_MINUS,pygame.K_KP_MINUS):audio.set_volume(audio.master_volume-.1)
        screen.fill((55,45,42));text('FIH / SOUND LIBRARY',24,18,f=title)
        for i,c in enumerate(cats):
            pygame.draw.rect(screen,(183,123,81) if i==cat else (92,72,61),(24+i*262,60,250,36),border_radius=4);text(c.upper(),37+i*262,68)
        start=max(0,min(selected-5,len(items)-12)); visible=items[start:start+12]
        for j,item in enumerate(visible):
            y=111+j*30
            if start+j==selected:pygame.draw.rect(screen,(101,121,77),(24,y-2,792,28),border_radius=3)
            text(item['title'],36,y);text(f"{item['duration_seconds']:.1f}s {'LOOP' if item['loop'] else ''}",645,y)
        text(status,24,480);text(f'Volume: {audio.master_volume:.0%} | +/- volume | S stop | Esc exit',24,506);text('Left/Right category | Up/Down track | Enter/Space play',24,531)
        pygame.display.flip();clock.tick(30)
    audio.stop();pygame.quit()

if __name__=='__main__':main()
