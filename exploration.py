"""Planet travel and deterministic, renderer-independent surface simulation."""

from collections import Counter
from dataclasses import dataclass
from math import atan2, hypot, pi

from player import Rect
from gear_balance import gear_stat, PLANET_OXYGEN
from biomes import BIOMES, LAYOUTS, mining_factor, step_enemies, enemy_positions


@dataclass(frozen=True)
class Planet:
    image: str
    name: str
    resources: tuple
    flight_seconds: int
    danger: int
    rare_resource: str | None = None
    rare_chance: float = 0.0


PLANETS = (
    Planet('mercury', '수성', ('mat_01', 'mat_03'), 4, 2),
    Planet('venus', '금성', ('mat_01', 'mat_03'), 5, 1),
    Planet('earth', '지구', ('mat_03',), 3, 0),
    Planet('mars', '화성', ('mat_01', 'mat_03'), 5, 1),
    Planet('jupiter', '목성', ('mat_02', 'mat_01'), 7, 3),
    Planet('saturn', '토성', ('mat_02', 'mat_01'), 8, 4),
    Planet('uranus', '천왕성', ('mat_02', 'mat_03'), 9, 5, 'item_chip', 0.25),
    Planet('neptune', '해왕성', ('mat_02', 'mat_01'), 10, 6, 'item_chip', 0.35),
    Planet('sun', '태양', ('mat_02', 'mat_03'), 12, 7, 'item_core', 0.20),
)
RARE_DROP_COOLDOWNS = {'item_chip': 75, 'item_core': 150}
MINION_RARE_CHANCE_SCALE = 0.35
RESOURCE_REFRESH_SECONDS = 30

SURFACE_ROOM = Rect(55, 90, 1225, 635)
SHIP_OBSTACLE = Rect(80, 350, 220, 425)
LANDING_POINT = (285, 320)
GEAR_CATEGORIES = ('drill', 'suit', 'oxygen')
NODE_POSITIONS = ((500, 420), (700, 510), (920, 410), (1090, 525),
                  (550, 220), (780, 315), (1020, 210), (380, 540))
GAS_POSITIONS = ((630, 350), (990, 550), (865, 170))


def gear_rank(image):
    if image.endswith('_03'):
        return 4
    if image.endswith('_advanced'):
        return 3
    return 2 if image.endswith('_02') else 1


@dataclass
class Deposit:
    x: float
    y: float
    resource: str
    remaining: int
    unstable: bool = False
    progress: float = 0.0
    strain: float = 0.0
    explosion_at: float | None = None
    heat: float = 0.0
    shell: float = 0.0
    weak_side: int = 1

    @property
    def sprite_stage(self):
        return 0 if self.remaining >= 4 else 1 if self.remaining >= 2 else 2


@dataclass
class Alien:
    x: float
    y: float
    health: float = 60
    alert_until: float = 0
    attack_at: float = 0
    moving: bool = False
    walk_time: float = 0
    facing_left: bool = True
    attack_started_at: float | None = None
    attack_target: tuple = (0, 0)
    hit_applied: bool = False
    species: str = "earth"
    max_health: float = 60
    windup: float = .34
    attack_duration: float = .65

    def animation_frame(self, now):
        if self.attack_started_at is not None:
            return 4 + min(3, int(max(0, now - self.attack_started_at) / self.attack_duration * 4))
        return int(self.walk_time * 9) % 4 if self.moving else 0


@dataclass(frozen=True)
class SurfaceEffect:
    name: str
    x: float
    y: float
    started_at: float
    duration: float
    flip: bool = False


class Expedition:
    def __init__(self, state):
        self.state = state
        self.destination = PLANETS[2]
        self.planet = None
        self.arrival_at = None
        self.flight_destination = None
        self.flight_origin = None
        self.loadout = {}
        self.active_loadout = {}
        self.outside = False
        self.health = 100.0
        self.oxygen = 0.0
        self.max_oxygen = 1.0
        self.drill_power = 1.0
        self.armor = 1.0
        self.nodes = []
        self.planet_resources = {}
        self.resource_refresh_at = {}
        self.planet_surface_times = {}
        self.aliens = []
        self.missiles = []
        self.strikes = []
        self.combat_visuals = []
        self.earned = Counter()
        self.notice = ''
        self.notice_until = 0.0
        self.surface_time = 0.0
        self.attack_ready_at = 0.0
        self.attack_started_at = None
        self.combat_cues = []
        self.attack_angle = 0.0
        self.attack_target = None
        self.attack_hit = False
        self.mining_node = None
        self.effects = []

    @property
    def flying(self):
        return self.arrival_at is not None

    @property
    def flight_remaining(self):
        return max(0.0, self.arrival_at - self.state.clock()) if self.flying else 0.0

    def announce(self, message):
        self.notice = message
        self.notice_until = self.state.clock() + 7

    def choose_gear(self, item):
        if self.flying or self.outside or self.state.session_over:
            return False
        parts = item.image.split('_')
        if len(parts) < 3 or parts[0] != 'eq' or parts[1] not in GEAR_CATEGORIES:
            return False
        if item not in self.state.inventory_items():
            return False
        token = (item.image, item.unit_id)
        self.loadout[parts[1]] = token
        return True

    def unequip_gear(self, category):
        if self.flying or self.outside or self.state.session_over:
            return False
        return self.loadout.pop(category, None) is not None

    def equipped_items(self):
        available = {(item.image, item.unit_id): item for item in self.state.inventory_items()}
        return {category: available[token] for category, token in self.loadout.items()
                if token in available}

    def launch_status(self):
        if self.state.session_over:
            return False, '운영 시간이 종료되었습니다.'
        if self.flying:
            return False, '행성으로 이동 중입니다.'
        if self.outside:
            return False, '먼저 우주선으로 돌아오세요.'
        if len(self.equipped_items()) != 3:
            return False, '인벤토리의 착용 칸에 드릴·우주복·산소 장치를 장착하세요.'
        return True, ''

    def launch(self):
        allowed, reason = self.launch_status()
        if not allowed:
            return False, reason
        self.flight_origin = self.planet
        self.flight_destination = self.destination
        self.arrival_at = self.state.clock() + self.destination.flight_seconds
        self.planet = None
        self.announce(f'{self.destination.name}으로 출발했습니다.')
        return True, ''

    def update_flight(self):
        if self.state.session_over:
            return
        self.update_resources()
        if self.flying and self.state.clock() >= self.arrival_at:
            self.planet = self.flight_destination
            self.arrival_at = None
            self.ensure_resources(self.planet)
            self.announce(f'{self.planet.name}에 도착했습니다. 우주선 밖으로 나갈 수 있습니다.')

    def make_resources(self, planet):
        return [Deposit(x, y, planet.resources[index % len(planet.resources)],
                        5, unstable=index % 3 == 1,
                        shell=1.5 if planet.image=='uranus' else 0, weak_side=1 if index%2 else -1)
                for index, (x, y) in enumerate(LAYOUTS[planet.image])]

    def ensure_resources(self, planet):
        if planet not in self.planet_resources:
            self.planet_resources[planet] = self.make_resources(planet)
            self.resource_refresh_at[planet] = self.state.effective_time + RESOURCE_REFRESH_SECONDS

    def update_resources(self):
        if self.state.session_over:
            return
        now = self.state.effective_time
        for planet, deadline in self.resource_refresh_at.items():
            if now >= deadline:
                self.planet_resources[planet] = self.make_resources(planet)
                periods = int((now-deadline) // RESOURCE_REFRESH_SECONDS) + 1
                self.resource_refresh_at[planet] = deadline + periods * RESOURCE_REFRESH_SECONDS
                if self.planet == planet:
                    self.nodes = self.planet_resources[planet]
                    self.mining_node = None

    def disembark_status(self):
        allowed, reason = self.launch_status()
        if not allowed:
            return False, reason
        if self.planet is None:
            return False, '먼저 목적지를 정하고 비행하세요.'
        if self.destination != self.planet:
            return False, f'{self.destination.name}으로 비행을 마친 뒤 우주선 밖으로 나갈 수 있습니다.'
        return True, ''

    def leave_ship(self, player):
        allowed, reason = self.disembark_status()
        if not allowed:
            return False, reason
        items = self.equipped_items()
        self.active_loadout = items
        drill, suit, oxygen = (items[category] for category in GEAR_CATEGORIES)
        self.drill_power = gear_stat(drill.image,drill.level,'drill')
        self.armor = gear_stat(suit.image,suit.level,'armor')
        self.max_oxygen = gear_stat(oxygen.image,oxygen.level,'oxygen')
        self.oxygen_drain = PLANET_OXYGEN[self.planet.image]*gear_stat(oxygen.image,oxygen.level,'drain')
        self.oxygen = float(self.max_oxygen)
        self.health = 100.0
        self.outside = True
        self.surface_time = self.planet_surface_times.get(self.planet, 0.0)
        self.attack_ready_at = 0.0
        self.attack_started_at = None
        self.attack_angle = 0.0
        self.attack_target = None
        self.attack_hit = False
        self.mining_node = None
        self.earned.clear()
        self.effects.clear()
        self.combat_cues.clear()
        self.ensure_resources(self.planet)
        self.update_resources()
        self.nodes = self.planet_resources[self.planet]
        profile = BIOMES[self.planet.image]
        self.aliens = [Alien(x, y,
                             health=60+profile.tier*40, max_health=60+profile.tier*40,
                             species=self.planet.image,
                             windup=.34 if profile.tier==0 else .6+profile.tier*.04,
                             attack_duration=.65 if profile.tier==0 else 1.35)
                       for x,y in enemy_positions(self.planet.image)]
        self.missiles.clear()
        self.strikes.clear()
        self.combat_visuals.clear()
        self.announce(profile.hint)
        player.x, player.y = LANDING_POINT
        return True, ''

    @property
    def obstacles(self):
        return (SHIP_OBSTACLE,) + tuple(Rect(node.x-28, node.y-12, node.x+28, node.y+20)
                                       for node in self.nodes if node.remaining > 0)

    def near_ship(self, player):
        return hypot(player.x - LANDING_POINT[0], player.y - LANDING_POINT[1]) <= 95

    def return_to_ship(self, player, rescued=False):
        if not self.outside:
            return False
        if not rescued and not self.near_ship(player):
            return False
        if rescued:
            for image, quantity in self.earned.items():
                inventory = self.state.resource_inventory(image)
                inventory[image] -= min(inventory[image], quantity)
        self.planet_surface_times[self.planet] = self.surface_time
        self.outside = False
        self.mining_node = None
        self.attack_started_at = None
        self.attack_target = None
        self.earned.clear()
        player.x, player.y = 640, 130
        self.announce('구조되었습니다. 이번 탐사에서 채집한 자원을 잃었습니다.' if rescued
                      else '우주선에 귀환했습니다. 채집한 자원이 가방에 보관되었습니다.')
        return True

    def nearest_node(self, player):
        active = [node for node in self.nodes if node.remaining > 0]
        if not active:
            return None
        node = min(active, key=lambda node: hypot(player.x - node.x, player.y - node.y))
        return node if hypot(player.x - node.x, player.y - node.y) <= 90 else None

    def gas_cycle(self, index, at=None):
        time = self.surface_time if at is None else at
        return (time + index * 3) % 11

    def gas_effect_time(self, index):
        phase = self.gas_cycle(index)
        if phase < 6:
            return None
        if phase < 8:
            return (phase - 6) / 2 * 1.15
        if phase < 9.5:
            return 1.15 + (phase - 8) / 1.5 * 1.45
        return 2.6 + (phase - 9.5) / 1.5 * 2.4

    def gas_phase(self, index, at=None):
        phase = self.gas_cycle(index, at)
        return 'warning' if 6 <= phase < 8 else 'active' if 8 <= phase < 9.5 else 'idle'

    def hurt(self, amount):
        self.health = max(0.0, self.health - amount * self.armor)

    @property
    def attacking(self):
        return self.attack_started_at is not None and self.surface_time < self.attack_started_at + 0.4

    def attack(self, player):
        if not self.outside or self.state.session_over or self.surface_time < self.attack_ready_at:
            return False
        self.attack_ready_at = self.surface_time + 0.4
        self.combat_cues.append("player_attack")
        self.attack_started_at = self.surface_time
        self.attack_hit = False
        self.mining_node = None
        targets = [alien for alien in self.aliens if alien.health > 0
                   and hypot(alien.x - player.x, alien.y - player.y) <= 115]
        self.attack_target = min(targets, key=lambda alien: hypot(alien.x-player.x, alien.y-player.y)) if targets else None
        if self.attack_target is not None:
            self.attack_angle = atan2(self.attack_target.y-player.y, self.attack_target.x-player.x)
            player.facing = ('right' if self.attack_target.x >= player.x else 'left')
        else:
            self.attack_angle = {'right': 0, 'left': pi, 'up': pi/2, 'down': -pi/2}[player.facing]
        return True

    def update_player_attack(self, player):
        if self.attack_started_at is None:
            return
        age = self.surface_time - self.attack_started_at
        if age >= 0.16 and not self.attack_hit:
            self.attack_hit = True
            alien = self.attack_target
            if alien is not None and alien.health > 0 and hypot(alien.x-player.x, alien.y-player.y) <= 115:
                alien.health -= 25 * self.drill_power
                self.combat_cues.append("player_hit")
                alien.alert_until = self.surface_time + 8
                self.effects.append(SurfaceEffect('hit-spark', alien.x-20, alien.y+24,
                                                  self.surface_time, 0.55))
        if age >= 0.4:
            self.attack_started_at = None
            self.attack_target = None

    def update_surface(self, player, dt, mining=False):
        if not self.outside or self.state.session_over or dt <= 0:
            return
        self.update_resources()
        # Substeps keep damage, mining and timed warnings consistent across frame rates.
        remaining = dt
        while remaining > 0 and self.outside:
            step = min(remaining, 0.05)
            self._surface_step(player, step, mining)
            remaining -= step

    @property
    def mining_seconds(self):
        return 1.6*BIOMES[self.planet.image].hardness

    def harvest_node(self, node):
        if node.remaining<=0 or not self.state.receive_resource(node.resource, 1):
            return False
        self.earned[node.resource] += 1
        node.remaining -= 1
        node.progress = max(0,node.progress-self.mining_seconds)
        self.effects.append(SurfaceEffect('dirt-explosion', node.x, node.y+8, self.surface_time,1.25))
        if node.remaining==0:
            rare=self.state.try_rare_drop(self.planet)
            if rare is not None:
                self.earned[rare]+=1
                self.announce('희귀 재료 발견 · '+('정밀제어칩' if rare=='item_chip' else '고출력 코어')+' +1!')
        return True

    def _surface_step(self, player, dt, mining):
        previous_time = self.surface_time
        self.surface_time += dt
        self.effects = [effect for effect in self.effects
                        if self.surface_time < effect.started_at + effect.duration]
        self.update_player_attack(player)
        self.oxygen = max(0.0, self.oxygen - dt * self.oxygen_drain)
        if self.oxygen <= 0:
            self.health = max(0.0, self.health - 9 * dt)
        previous_node = self.mining_node
        self.mining_node = self.nearest_node(player) if mining and not self.attacking else None
        if (BIOMES[self.planet.image].mode=='pressure' and not mining and not self.attacking
                and previous_node is not None and previous_node.progress>=self.mining_seconds
                and hypot(player.x-previous_node.x,player.y-previous_node.y)<=90):
            self.harvest_node(previous_node)
        for deposit in self.nodes:
            if deposit is not self.mining_node:
                deposit.heat=max(0,deposit.heat-dt*2)
                if deposit.explosion_at is None: deposit.strain=max(0,deposit.strain-dt*2)
        if self.mining_node is not None:
            node = self.mining_node
            inventory = self.state.resource_inventory(node.resource)
            if inventory[node.resource] == 0 and node.resource not in self.state.reserved_craft_materials and self.state.inventory_free == 0:
                self.mining_node = None
                self.announce('가방이 가득 찼습니다. 우주선으로 귀환해 보관하세요.')
            else:
                node.progress += dt * self.drill_power * mining_factor(self,node,player,dt)
                if node.unstable and node.explosion_at is None:
                    node.strain += dt
                    if node.strain >= 2*BIOMES[self.planet.image].hardness:
                        node.explosion_at = self.surface_time + 1.5
                if BIOMES[self.planet.image].mode=='pressure':
                    node.progress=min(self.mining_seconds,node.progress)
                elif node.progress>=self.mining_seconds:
                    self.harvest_node(node)
        for node in self.nodes:
            if node.explosion_at is not None and self.surface_time >= node.explosion_at:
                self.combat_cues.append("ore_explosion")
                self.effects.append(SurfaceEffect('small-explosion', node.x, node.y,
                                                  self.surface_time, 5.45))
                if self.mining_node is node:
                    self.mining_node = None
                if hypot(player.x - node.x, player.y - node.y) <= 115:
                    self.hurt(38 + self.planet.danger * 3)
                node.remaining = 0
                node.explosion_at = None
        for index, (x, y) in enumerate(GAS_POSITIONS):
            if self.gas_phase(index) == 'active':
                if self.gas_phase(index, previous_time) != 'active':
                    self.combat_cues.append("gas_burst")
                if hypot(player.x - x, player.y - y) < 72:
                    self.hurt((14 + self.planet.danger * 2) * dt)
        step_enemies(self,player,dt)
        for alien in self.aliens:
            if alien.species != 'earth':
                continue
            alien.moving = False
            if alien.health <= 0:
                continue
            distance = hypot(alien.x - player.x, alien.y - player.y)
            if self.mining_node is not None and distance < 650:
                alien.alert_until = self.surface_time + 8
            if alien.attack_started_at is not None:
                age = self.surface_time - alien.attack_started_at
                if age >= 0.34 and not alien.hit_applied:
                    alien.hit_applied = True
                    self.combat_cues.append("attack_earth")
                    target_x, target_y = alien.attack_target
                    effect_x = target_x + (45 if alien.facing_left else -45)
                    self.effects.append(SurfaceEffect('claw-swipe', effect_x, target_y + 30,
                                                      self.surface_time, 0.9, alien.facing_left))
                    if hypot(player.x - target_x, player.y - target_y) <= 45 and distance <= 85:
                        self.hurt(10 + self.planet.danger * 2)
                if age >= 0.65:
                    alien.attack_started_at = None
                continue
            alien.facing_left = player.x < alien.x
            if alien.alert_until > self.surface_time and distance > 43:
                travel = min((42 + self.planet.danger * 6) * dt, distance - 43)
                alien.x += (player.x - alien.x) / distance * travel
                alien.y += (player.y - alien.y) / distance * travel
                alien.moving = travel > 0
                alien.walk_time += dt
                distance = hypot(alien.x - player.x, alien.y - player.y)
            if distance <= 55 and self.surface_time >= alien.attack_at:
                alien.attack_started_at = self.surface_time
                alien.attack_target = (player.x, player.y)
                alien.hit_applied = False
                alien.attack_at = self.surface_time + 1.1
                alien.moving = False
        if self.health <= 0:
            self.return_to_ship(player, rescued=True)
