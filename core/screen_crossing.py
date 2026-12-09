"""Cross-sections for readable paper-screen bridges, continuous with footsteps."""
from math import isfinite, pi, sin
import random

from PIL import Image, ImageDraw


def measure(raw,metre):
    # Same ground profile drives the props and the actors. Coordinates are image
    # fractions (y down), but clearance is returned in authored metres.
    left,right=raw["banks"]
    return dict(id=raw["id"],deck_y=raw["deck"],bank_y=raw["landing"],
        water_y=raw["waterline"],clearance_m=round((raw["waterline"]-raw["deck"]-.015)/metre,3),
        state=raw.get("state","flow"),clear_span=round(right-left,3))


def check(raw,metre):
    def digit(k,lo,hi):
        q=raw.get(k)
        return type(q) in (float,int) and isfinite(q) and lo<=q<=hi
    if not isinstance(raw,dict) or set(raw)-{"id","banks","deck","landing","waterline","approach","state","velocity","reason"}:
        raise ValueError("crossing uses id, banks, deck, landing, waterline, approach, state and velocity")
    if not isinstance(raw.get("id"),str) or not raw["id"].strip():
        raise ValueError("crossing needs a stable id")
    if "reason" in raw and (not isinstance(raw["reason"],str) or not raw["reason"].strip()):
        raise ValueError("give a reason for an intentional world-state change")
    b=raw.get("banks")
    if not isinstance(b,list) or len(b)!=2 or not all(type(v) in (int,float) and .10<=v<=.90 for v in b) or b[1]-b[0]<.29:
        raise ValueError("crossing needs distinct left and right banks and a visible span")
    if not digit("deck",.41,.61) or not digit("landing",.44,.63) or not digit("waterline",.55,.70) or not digit("approach",.06,.29):
        raise ValueError("crossing needs bounded deck, landings, waterline and approach")
    rise=raw["landing"]-raw["deck"]
    if not 0<=rise<=raw["approach"]*.5625*.42:
        raise ValueError("crossing approaches must meet the deck without an abrupt or impossible slope")
    if raw["waterline"]-raw["landing"]<.039:
        raise ValueError("keep a visibly recessed channel below both banks")
    if measure(raw,metre)["clearance_m"]<.67:
        raise ValueError("show at least .67 m of open clearance below this bridge, not a fence on the ground")
    state=raw.get("state","flow")
    v=raw.get("velocity",.43 if state=="flow" else 0.)
    if state not in ("flow","still","dry") or type(v) not in (float,int) or not isfinite(v) or not -1<=v<=1:
        raise ValueError("crossing state is flow/still/dry; velocity ranges -1 to 1")
    if state=="flow" and abs(v)<.035 or state!="flow" and v!=0:
        raise ValueError("only a flowing channel should have a nonzero directional velocity")


def support(raw,x):
    left,right=raw["banks"]
    approach=raw["approach"]
    a,b=raw["deck"],raw["landing"]
    slope=max(0.,left-x,x-right)
    return a+(b-a)*min(1.,slope/approach)


class Crossing:
    def __init__(self,raw,size,colors,seed,start):
        self.r=raw;self.w,self.h=size;self.colors=colors;self.start=start
        self.state=raw.get("state","flow")
        self.v=raw.get("velocity",.43 if self.state=="flow" else 0.)
        rng=random.Random(seed+901)
        self.ripples=[(rng.random(),rng.random(),rng.random()) for _ in range(36)]
        self.cache={}

    def ink(self,a):
        base,light=self.colors["base"],self.colors["light"]
        return tuple(round(c*a+b*(1-a)) for c,b in zip(base,light))+(255,)

    def _static(self,pan):
        r=self.r;left,right=r["banks"];deck,bank,water=r["deck"],r["landing"],r["waterline"];q=r["approach"]
        A,B=left-q,right+q
        w,h=self.w,self.h
        base=Image.new("RGBA",(w,h)); front=Image.new("RGBA",(w,h))
        d=ImageDraw.Draw(base);f=ImageDraw.Draw(front)
        pt=lambda a:[((x+pan)*w,y*h) for x,y in a]
        def shape(canvas,pts,ink):
            canvas.polygon(pt(pts),fill=self.ink(ink))
        def line(canvas,pts,ink,k):
            canvas.line(pt(pts),fill=self.ink(ink),width=max(1,round(k*h)),joint="curve")
        # Two shore faces and their visible toes; the channel opens toward the
        # screen foreground. Do not use a single opaque polygon under the span.
        shape(d,[(-.4,bank),(A,bank),(left-.022,water-.025),
              (left-.062,water+.013),(left-.115,water+.062),(-.4,water+.074)],.82)
        shape(d,[(B,bank),(1.4,bank),(1.4,water+.075),(right+.119,water+.060),
              (right+.05,water+.014),(right+.015,water-.025)],.80)
        line(d,[(-.35,bank),(A,bank),(left-.022,water-.025),(left-.119,water+.061)],.68,.0026)
        line(d,[(1.35,bank),(B,bank),(right+.015,water-.025),(right+.119,water+.060)],.64,.0026)
        # Absolute stream profile remains at fixed elevation below the deck.
        coords=[(left-.020,water-.003),(right+.018,water-.003),(right+.126,water+.066),
                (right+.152,water+.083),(left-.150,water+.083),(left-.126,water+.066)]
        shape(d,coords,.62 if self.state!="dry" else .75)
        # Fine uneven flecks, not a stack of uniformly spaced lines that
        # could be read as stairs. Dynamic broken glints get painted later.
        for i in range(1,13):
            a=i/13; y=water+.074*a
            x0=left+.12-.145*a+.056*sin(i*2.12)
            x1=right-.08+.115*a-.075*sin(i*1.8)
            k=1 if i%3 else -1
            line(d,[(x0,y),(x0+(x1-x0)*.31,y+.0014*k),
                (x0+(x1-x0)*.68,y-.0018*k),(x1,y+.0013)],.64+a*.20,.0016+.0011*a)
        # Bank-side abutments plus a narrower central pier make support obvious,
        # with separate water openings to either side.
        for x,side in ((left+.010,-1),(right-.010,1)):
            shape(f,[(x-.022,deck+.012),(x+.024,deck+.012),(x+.027,water+.012),
                (x+.033,water+.019),(x-.031,water+.018),(x-.025,water+.009)],.91)
            line(f,[(x+side*.021,deck+.024),(x+side*.021,water+.008)],.74,.003)
        mid=(left+right)/2
        shape(f,[(mid-.014,deck+.013),(mid+.015,deck+.013),(mid+.016,water+.019),
           (mid+.030,water+.027),(mid-.031,water+.027),(mid-.014,water+.018)],.95)
        line(f,[(mid+.017,deck+.023),(mid+.017,water+.018)],.73,.003)
        top=[(-.4,bank),(A,bank),(left,deck),(right,deck),(B,bank),(1.4,bank)]
        shape(d,top+[(x,y+.014) for x,y in reversed(top)],.93)
        line(f,top,.71,.0028)
        line(f,[(A,bank+.014),(left,deck+.015),(right,deck+.015),(B,bank+.014)],.86,.003)
        # Foreground rail is above and in front of the actor, not behind feet.
        posts=[left+(right-left)*i/5 for i in range(6)]
        y=deck-.053
        line(f,[(left,y),((left+right)/2,y+.002),(right,y)],.93,.005)
        for x in posts:
            line(f,[(x,y-.004),(x,deck+.006)],.90,.006)
        for i in range(12):
            z=left+(right-left)*(i+.5)/12
            line(f,[(z,deck+.004),(z+.001,deck+.013)],.72,.0012)
        return base,front

    def paint(self,t,pan):
        key=round(pan,5)
        if key not in self.cache:
            if len(self.cache)>=4:self.cache.clear()
            self.cache[key]=self._static(pan)
        base,fore=self.cache[key]
        img=base.copy()
        d=ImageDraw.Draw(img)
        left,right=self.r["banks"];y0=self.r["waterline"]
        w,h=self.w,self.h
        T=self.start+t
        if self.state=="dry":
            for a,b,k in self.ripples[::4]:
                x=left+.051+a*(right-left-.10)
                y=y0+b*.062
                pts=[(x,y),(x+.02*k,y-.004),(x+.045*k,y+.008),(x+.065*k,y+.008)]
                d.line([((xx+pan)*w,yy*h) for xx,yy in pts],fill=self.ink(.94),width=max(1,round(h*.0012)))
        else:
            for a,b,k in self.ripples:
                # Seamless wrap takes place outside the visible stream, and
                # pulse fades before a stroke reaches either bank.
                center=(a+self.v*T*(.039+.029*k))%1.
                alpha=sin(pi*center)**2
                if alpha < .09: continue
                y=y0+.009+.057*b+.002*sin(pi*(b+T*.44+a))
                if self.state=="still":
                    y=y0+.009+.057*b
                low,high=left-.008-.10*b,right+.008+.10*b
                x=low+(high-low)*center
                span=.023+.078*k+b*.019
                x0=max(low+.008,x-span/2);x1=min(high-.008,x+span/2)
                if x1>x0:
                    d.line(((x0+pan)*w,y*h,(x1+pan)*w,(y+.0011*k)*h),
                         fill=self.ink(.76-.47*alpha*(.4+.6*k)),width=max(1,round(h*(.001+.0013*k))))
        return img,fore


def cut_issue(previous,current):
    """A reusable authored continuity check, not optical scene understanding."""
    a=previous.get("kelir",{}).get("screen",{}).get("crossing")
    b=current.get("kelir",{}).get("screen",{}).get("crossing")
    if not a or not b or a["id"]!=b["id"] or b.get("reason"):
        return None
    fields=("banks","deck","landing","waterline","approach")
    changed=[k for k in fields if a[k]!=b[k]]
    for k in ("state","velocity"):
        default="flow" if k=="state" else (.43 if a.get("state","flow")=="flow" else 0.)
        if a.get(k,default)!=b.get(k,default):
            changed.append(k)
    return (f"{b['id']} changes " + ", ".join(changed) + " across the cut") if changed else None
