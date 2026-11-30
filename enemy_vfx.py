"""PixelFX combat telegraphs and impacts, without geometric range outlines."""
from math import cos, sin

def draw_enemy_vfx(game):
    exp=game.expedition
    now=exp.surface_time
    fx=game.surface_effects
    for shot in exp.missiles:
        name='plasma-ball' if shot.kind=='homing' else 'poison-cloud'
        fx[name].draw(.3+now%1.2,shot.x,shot.y,.55 if shot.kind=='homing' else .32,loop=True)
    for strike in exp.strikes:
        if strike.hit: continue
        progress=max(0,min(1,1-(strike.hit_at-now)/.55))
        if strike.kind in ('nova','flame'):
            for dx,dy in ((0,0),(-.5,-.2),(.45,.15),(.1,-.45)):
                fx['spirit-flame'].draw(.25+progress*1.2,strike.x+dx*strike.radius,
                                        strike.y+dy*strike.radius,.65+progress*.4,loop=True)
        elif strike.kind=='slam':
            for dx in (-.5,0,.5):
                fx['ice-crystal'].draw(.25+progress*.9,strike.x+dx*strike.radius,strike.y,.7,loop=True)
        elif strike.kind=='dash':
            for part in (.3,.6,1):
                ox,oy=strike.origin
                fx['dirt-explosion'].draw(.1+progress*.4,ox+(strike.x-ox)*part,
                                           oy+(strike.y-oy)*part,.35)
        else:
            fx['charge-up'].draw(.35+progress*1.25,strike.x,strike.y,.9,loop=False)
    for visual in exp.combat_visuals:
        age=now-visual.started_at
        if visual.kind=='nova':
            for dx,dy in ((0,0),(-.5,-.2),(.45,.15),(.1,-.45)):
                fx['flame-pillar'].draw(age+.6,visual.x+dx*visual.radius,visual.y+dy*visual.radius,1.35,loop=False)
            continue
        if visual.kind=='slam':
            for flip in (False,True):
                fx['ice-spikes'].draw(age+.44,visual.x,visual.y,.6,flip=flip,loop=False)
            continue
        name={'nova':'flame-pillar','flame':'fire-breath','lightning':'lightning-strike',
              'spin':'spin-slash','slam':'ice-spikes','dash':'ground-slam'}[visual.kind]
        scale={'nova':1.6,'flame':1.2,'lightning':1.15,'spin':1.6,'slam':1.35,'dash':1.0}[visual.kind]
        offset = .76 if visual.kind=='lightning' else .1 if visual.kind=='spin' else 0
        fx[name].draw(age+offset,visual.x,visual.y,scale,loop=False,
                      rotation=visual.direction if visual.kind=='flame' else 0)
