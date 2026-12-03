"""Cosmetic animation math and cached nearest-neighbor rod rotations; no RNG."""
import math
import pygame


def ease(value):
    value=max(0.0,min(1.0,value))
    return value*value*(3-2*value)


def mix_angle(first,second,amount):
    delta=(second-first+180)%360-180
    return first+delta*amount


def cast_angle(progress,entry,back,forward,rest):
    if progress<.22:return mix_angle(entry,back,ease(progress/.22))
    if progress<.55:return mix_angle(back,forward,ease((progress-.22)/.33))
    return mix_angle(forward,rest,ease((progress-.55)/.45))


def line_points(start,end,sag=0,segments=8):
    start,end=pygame.Vector2(start),pygame.Vector2(end)
    points=[]
    for index in range(segments+1):
        amount=index/segments
        point=start.lerp(end,amount)
        point.y+=4*amount*(1-amount)*sag
        points.append((round(point.x),round(point.y)))
    return points


def cast_flight(start,end,amount):
    """A parabolic cast, including exact endpoints, without changing cast time."""
    amount=max(0.0,min(1.0,amount))
    point=pygame.Vector2(start).lerp(end,amount)
    point.y-=math.sin(math.pi*amount)*18
    return point


class RodVisual:
    STEP=3

    def __init__(self,assets,rod):
        self.rod=rod
        self.native=pygame.Vector2(rod['tip_px'])-rod['grip_px']
        source=assets.image(rod['sprite'])
        center=pygame.Vector2(source.get_rect().center)
        self.variants={}
        for angle in range(-180,181,self.STEP):
            image=pygame.transform.rotate(source,-angle)
            grip=(pygame.Vector2(rod['grip_px'])-center).rotate(angle)+image.get_rect().center
            tip=self.native.rotate(angle)
            self.variants[(angle,1)]=(image,tuple(grip),tuple(tip))
            self.variants[(angle,-1)]=(pygame.transform.flip(image,True,False),
                (image.get_width()-1-grip.x,grip.y),(-tip.x,tip.y))

    def angle_for(self,frame):
        return self.native.angle_to(pygame.Vector2(frame['rod_tip'])-frame['hand'])

    def attachment(self,hand,angle,facing):
        angle=(angle+180)%360-180
        key=round(angle/self.STEP)*self.STEP
        image,grip,offset=self.variants[(key,facing)]
        hand=pygame.Vector2(hand)
        position=(round(hand.x-grip[0]),round(hand.y-grip[1]))
        tip=(round(hand.x+offset[0]),round(hand.y+offset[1]))
        return image,position,tip
