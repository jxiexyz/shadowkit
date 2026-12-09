"""Low amber rear light, shadow-valued materials, and suspended floor haze.

The look works on the already projected metric world. It does not move a
surface, change camera geometry, color the body, or invent scenery.
"""
from functools import lru_cache
from math import exp, isfinite

import numpy as np
from PIL import Image

from .common import config

INK = (23, 15, 10)
AIR = (142, 69, 33)
SHADE = (17, 11, 8)
BOUNDS = {
    "backlight": (.70, 1.18),
    "haze": (.32, 1.38),
    "falloff": (.34, .80),
    "detail": (.42, 1.12),
    "accent": (.62, 1.06),
}


@lru_cache(maxsize=1)
def defaults():
    return config("kelir_look")["amber_shadow"]


def check(raw):
    if not isinstance(raw,dict) or raw.keys()-set(BOUNDS)-{"key"}:
        raise ValueError("look only accepts backlight, haze, falloff, detail, accent and key")
    for name,value in raw.items():
        if name=="key":
            if not isinstance(value,list) or len(value)!=3 or any(
                    type(v) not in (int,float) or not isfinite(v) or not a<=v<=b
                    for v,(a,b) in zip(value,((-65,65),(0,7),(-65,70)))):
                raise ValueError("look.key needs a world [x,y,z] in meters")
        else:
            a,b=BOUNDS[name]
            if type(value) not in (int,float) or not isfinite(value) or not a<=value<=b:
                raise ValueError(f"look.{name} must be between {a} and {b}")


def luminance(color):
    return color[0]*.2126+color[1]*.7152+color[2]*.0722


def smooth(a,b,x):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)


class Look:
    def __init__(self, values=None, source_palette=None):
        self.values={**defaults(),**(values or {})}
        source=source_palette or {}
        self.glow_scale=min(1.075,max(.91,1+(luminance(source.get("glow",(177,125,66)))-131)*.0019))
        self.sky_scale=min(1.1,max(.94,1+(luminance(source.get("sky",(34,32,26)))-32)*.0024))
        self.air_color=tuple(round(c*min(1.12,max(.88,1+(luminance(source.get("mist",(119,91,55)))-95)*.004))) for c in AIR)
        self._cache={}

    def summary(self):
        return dict(preset="amber_shadow",**self.values)

    def center(self, cam):
        # Default is diffuse rear haze at the horizon. An explicit practical
        # source can instead travel naturally in projection with the camera.
        h=cam.horizon/cam.h
        x,y=.50,h+.006
        if "key" in self.values:
            hit=cam.project(self.values["key"])
            if hit is not None:
                sx,sy,z=hit
                weight=min(1,max(0,(z-.40)/2.))
                x+=(max(.12,min(.88,sx/cam.w))-x)*weight
                y+=(max(.32,min(.64,sy/cam.h))-y)*weight
        return x,y

    def layers(self, cam):
        x0,y0=self.center(cam)
        key=(round(x0,5),round(y0,5),cam.horizon,cam.w,cam.h)
        if key in self._cache:
            return self._cache[key]
        if len(self._cache)>=3:
            self._cache.clear()
        w,h=max(64,cam.w//4),max(112,cam.h//4)
        xx=(np.arange(w,dtype=np.float32)[None,:]+.5)/w
        yy=(np.arange(h,dtype=np.float32)[:,None]+.5)/h
        dx,dy=xx-x0,yy-y0
        power=self.values["backlight"]*self.glow_scale
        core=np.exp(-((dx/.39)**2+(dy/.225)**2))
        broad=np.exp(-((dx/.55)**2+(dy/.295)**2))
        low=np.maximum(0,yy-cam.horizon/cam.h)
        ground=smooth(0,.023,low)
        # Rear sky is lit from the horizon; the light falls away on the floor.
        spill=1-ground*(.25+.60*smooth(0,.26,low))
        weight=np.minimum(1.03,(core*.72+broad*.28)*spill*power)
        base=self.sky_scale*np.array((24.,14.,9.),dtype=np.float32)
        strongest=np.array((187.,92.,34.),dtype=np.float32)
        rgb=base+weight[...,None]*strongest
        # Color the shared far haze, not each layer independently.
        plate=Image.fromarray(np.uint8(np.clip(rgb,0,255))).resize((cam.w,cam.h),Image.Resampling.BILINEAR)
        theater=(1-np.exp(-((dx/.51)**2+((dy+.012)/.39)**2)))
        vignette=theater*self.values["falloff"]
        mist1=np.exp(-((yy-(y0+.113))/.065)**2)
        mist2=np.exp(-((yy-(y0+.178)+.014*(xx-.50))/.041)**2)
        side=np.exp(-((dx/.46)**2))
        air=(mist1*.165+mist2*.090)*side*self.values["haze"]
        def mask(v):
            return Image.fromarray(np.uint8(np.clip(v*255,0,255))).resize((cam.w,cam.h),Image.Resampling.BILINEAR)
        self._cache[key]=(plate,mask(vignette),mask(air))
        return self._cache[key]

    def material(self, color, distance, material, ground=False, *, fog_distance=31):
        """Value and object silhouette outrank raw paint color under rear light."""
        r,g,b=color
        y=luminance(color)
        detail=self.values["detail"]
        air=1-exp(-max(0,distance)*self.values["haze"]/fog_distance)
        if material=="light":
            a=self.values["accent"]
            k=(95.+y*.32)*(1-air*.26)*a
            return round(k),round(k*.56),round(k*.29)
        # Preserve the value relationship of named materials, but compress
        # clashing greens/blues; wood, plaster, tiles and water still separate.
        bounce=(min(27,max(-12,(y-56)*(.29 if ground else .22)))*detail)
        relative=(min(7,max(-7,(r-b)*.055)))*detail
        if ground:
            hi=58.+bounce+air*37
            return round(hi+relative),round(hi*.58),round(hi*.34-relative*.21)
        hi=30.+bounce+air*69
        return round(hi+relative),round(hi*(.57+.025*air)),round(hi*.36-relative*.20)

    def finish(self, picture, cam):
        _,vignette,air=self.layers(cam)
        out=picture.convert("RGB")
        out=Image.composite(Image.new("RGB",out.size,SHADE),out,vignette)
        return Image.composite(Image.new("RGB",out.size,self.air_color),out,air)
