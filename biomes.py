"""Planet-specific mining rules and telegraphed enemy attacks."""
from dataclasses import dataclass
from math import hypot, atan2, cos, sin, pi

@dataclass(frozen=True)
class Biome:
    name: str
    tier: int
    hardness: float
    count: int
    atlas: str
    offset: int
    mode: str
    attack: str
    hint: str

BIOMES = {
 'earth': Biome('초원 딱정벌레',0,1,1,'inner',0,'plain','bite','E를 길게 눌러 채굴'),
 'venus': Biome('산성 주머니벌레',1,1.35,2,'inner',8,'acid','acid','연속 채굴 시 부식 · 쉬면 회복'),
 'mars': Biome('붉은 돌진수',1,1.35,2,'inner',16,'weak','dash','광맥 화살표 방향에서 빠르게 채굴'),
 'mercury': Biome('열기 도마뱀',2,1.6,3,'middle',0,'heat','flame','과열되기 전에 E를 놓고 냉각'),
 'jupiter': Biome('번개 부유체',3,2,4,'middle',8,'electric','lightning','방전이 멎는 동안 채굴'),
 'saturn': Biome('고리 수호자',4,2.5,5,'middle',16,'shield','spin','보호막이 열릴 때 채굴'),
 'uranus': Biome('빙하 거인',5,3,6,'outer',0,'ice','slam','얼음 껍질을 먼저 깨고 채굴'),
 'neptune': Biome('심해 추적자',6,3.6,7,'outer',8,'pressure','homing','압력 막대가 차면 E를 놓아 획득'),
 'sun': Biome('태양 정령',7,4.2,8,'outer',16,'solar','nova','짧게 채굴하고 냉각을 반복'),
}
LAYOUTS = {
 'earth':((500,420),(700,510),(920,410),(1090,525),(550,220),(780,315),(1020,210),(380,540)),
 'venus':((420,500),(610,540),(820,510),(1030,540),(470,190),(660,230),(870,190),(1080,260)),
 'mars':((460,540),(620,440),(800,540),(990,440),(480,210),(650,320),(850,210),(1070,310)),
 'mercury':((420,530),(600,530),(780,530),(1030,530),(460,200),(640,200),(820,200),(1050,200)),
 'jupiter':((470,450),(700,550),(940,470),(1100,330),(940,190),(700,170),(490,240),(730,360)),
 'saturn':((450,500),(690,530),(960,530),(1100,390),(1030,190),(780,180),(530,190),(780,360)),
 'uranus':((400,540),(630,540),(850,540),(1090,540),(450,190),(680,190),(900,190),(1110,190)),
 'neptune':((430,530),(630,410),(840,530),(1060,420),(430,180),(650,280),(860,180),(1090,280)),
 'sun':((440,500),(690,530),(980,520),(1100,360),(1020,170),(750,170),(470,190),(760,350)),
}

def enemy_positions(key):
    profile = BIOMES[key]
    seed = sum(map(ord,key))
    candidates = [(x,y) for x in range(560,1161,100) for y in range(150,571,105)]
    candidates.sort(key=lambda point:(point[0]*17+point[1]*31+seed*13)%997)
    result=[]
    for point in candidates:
        if all(hypot(point[0]-x,point[1]-y)>85 for x,y in LAYOUTS[key]) and all(
                hypot(point[0]-x,point[1]-y)>100 for x,y in result):
            result.append(point)
            if len(result)==profile.count: return result
    raise ValueError('Not enough safe monster spawn points')

@dataclass
class Missile:
    x: float
    y: float
    vx: float
    vy: float
    damage: float
    expires: float
    kind: str

@dataclass
class Strike:
    x: float
    y: float
    radius: float
    damage: float
    hit_at: float
    kind: str
    origin: tuple
    direction: float = 0
    hit: bool = False


@dataclass(frozen=True)
class CombatVisual:
    kind: str
    x: float
    y: float
    started_at: float
    radius: float
    direction: float


def mining_factor(exp, node, player, dt):
    biome = BIOMES[exp.planet.image]
    mode = biome.mode
    node.heat = min(6 if mode=='acid' else 3 if mode=='heat' else 2.2 if mode=='solar' else 6,
                    node.heat+dt)
    if mode == 'acid': return 1/(1+node.heat*.35)
    if mode in ('heat','solar'):
        return 0 if node.heat >= (3 if mode=='heat' else 2.2) else 1
    if mode == 'weak': return 1.2 if (player.x-node.x)*node.weak_side > 0 else .65
    if mode == 'electric': return 0 if exp.surface_time%5 < 1.5 else 1
    if mode == 'shield': return 0 if exp.surface_time%6 < 2.5 else 1
    if mode == 'ice' and node.shell > 0:
        node.shell = max(0,node.shell-dt*exp.drill_power)
        return 0
    return 1


def step_enemies(exp, player, dt):
    now=exp.surface_time
    for alien in exp.aliens:
        if alien.species=='earth' or alien.health<=0: continue
        profile=BIOMES[alien.species]
        alien.moving=False
        distance=hypot(player.x-alien.x,player.y-alien.y)
        alien.facing_left=player.x<alien.x
        if exp.mining_node is not None and distance<750: alien.alert_until=now+10
        if alien.attack_started_at is not None:
            age=now-alien.attack_started_at
            if age>=alien.windup and not alien.hit_applied:
                alien.hit_applied=True
                exp.combat_cues.append("attack_" + alien.species)
                tx,ty=alien.attack_target
                angle=atan2(ty-alien.y,tx-alien.x)
                damage=30 if alien.species=='sun' else 13+profile.tier*4
                if profile.attack in ('acid','homing'):
                    speed=160 if profile.attack=='acid' else 125
                    exp.missiles.append(Missile(alien.x,alien.y,cos(angle)*speed,sin(angle)*speed,
                                                damage,now+4,profile.attack))
                else:
                    radius={'dash':40,'flame':160,'lightning':65,'spin':125,'slam':100,'nova':175}[profile.attack]
                    if profile.attack in ('spin','nova','flame'): tx,ty=alien.x,alien.y
                    exp.strikes.append(Strike(tx,ty,radius,damage,now+.55,profile.attack,(alien.x,alien.y),angle))
            if profile.attack=='dash' and alien.windup<=age<alien.windup+.3:
                tx,ty=alien.attack_target
                length=hypot(tx-alien.x,ty-alien.y)
                if length>1:
                    travel=min(length,dt*430)
                    alien.x+=(tx-alien.x)/length*travel; alien.y+=(ty-alien.y)/length*travel
            if age>=alien.attack_duration: alien.attack_started_at=None
            continue
        reach={'acid':270,'homing':300,'lightning':300,'flame':160,'spin':125,'slam':160,'nova':190,'dash':240}[profile.attack]
        if distance<=reach and now>=alien.attack_at:
            alien.attack_started_at=now; alien.attack_target=(player.x,player.y); alien.hit_applied=False
            alien.attack_at=now+(3.2 if alien.species=='sun' else max(1.6,3-profile.tier*.12))
        elif alien.alert_until>now and distance>reach*.8:
            travel=min(distance-reach*.8,dt*(50+profile.tier*7))
            alien.x+=(player.x-alien.x)/distance*travel; alien.y+=(player.y-alien.y)/distance*travel
            alien.moving=True; alien.walk_time+=dt
    exp.combat_visuals = [v for v in exp.combat_visuals if now-v.started_at<3]
    for shot in exp.missiles[:]:
        if shot.kind=='homing':
            dx,dy=player.x-shot.x,player.y-shot.y; length=max(1,hypot(dx,dy))
            mix=min(1,dt*1.6)
            shot.vx=shot.vx*(1-mix)+dx/length*125*mix
            shot.vy=shot.vy*(1-mix)+dy/length*125*mix
        shot.x+=shot.vx*dt; shot.y+=shot.vy*dt
        if hypot(player.x-shot.x,player.y-shot.y)<23:
            exp.hurt(shot.damage); exp.missiles.remove(shot)
        elif now>=shot.expires: exp.missiles.remove(shot)
    for strike in exp.strikes[:]:
        if not strike.hit and now>=strike.hit_at:
            strike.hit=True
            exp.combat_visuals.append(CombatVisual(strike.kind,strike.x,strike.y,now,strike.radius,strike.direction))
            distance=hypot(player.x-strike.x,player.y-strike.y)
            hit=distance<=strike.radius
            if strike.kind=='flame':
                angle=atan2(player.y-strike.y,player.x-strike.x)
                delta=(angle-strike.direction+pi)%(2*pi)-pi
                hit=hit and abs(delta)<.55
            if hit: exp.hurt(strike.damage)
        if now>strike.hit_at+.45: exp.strikes.remove(strike)
