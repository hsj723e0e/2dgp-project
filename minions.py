"""Workshop companion ownership and equipment slots."""

from dataclasses import dataclass, field, replace
from math import hypot
from gear_balance import gear_stat, rank, PLANET_OXYGEN, RECOMMENDED, MAX_ENHANCEMENT

MINION_PRICES = (1000, 5000, 10000)
MINION_POSITIONS = ((850, 65), (950, 65), (1050, 65))
GEAR_CATEGORIES = ('drill', 'suit', 'oxygen')
DOOR_POSITION = (640, 384)
MATERIAL_STORAGE_POSITION = (255, 230)
MINION_WALK_SPEED = 190
UNLOAD_SECONDS = 0.8
DISPATCH_LABELS = {'departing': '출발 준비', 'travelling': '행성으로 이동 중',
                   'gathering': '채집 중', 'returning': '우주선 귀환 중',
                   'delivering': '재료 운반 중', 'unloading': '재료 보관 중',
                   'homing': '자리로 복귀 중', 'idle': '대기 중'}


@dataclass
class Minion:
    price: int
    owned: bool = False
    loadout: dict = field(default_factory=dict)
    dispatch: "MinionDispatch | None" = None
    last_dispatch: "MinionDispatch | None" = None

    def equipped_items(self, state):
        items = {}
        for category, item in self.loadout.items():
            if item.unit_id is None:
                level = state.personal_equipment.get(item.image)
                if level is not None:
                    items[category] = replace(item, level=level)
            else:
                items[category] = item
        return items


@dataclass(frozen=True)
class DispatchPlan:
    gather_seconds: float
    quantity: int
    safe_seconds: float
    reason: str
    weak_categories: tuple

    @property
    def expected_quantity(self):
        return int(self.quantity*min(1,self.safe_seconds/self.gather_seconds)+1e-9)

    @property
    def early(self):
        return self.safe_seconds < self.gather_seconds-1e-8


def plan_dispatch(items, planet):
    tier, level = RECOMMENDED[planet.image]
    suffix={1:'01',2:'02',3:'advanced',4:'03'}[tier]
    target=f'eq_drill_{suffix}'
    drill,suit,oxygen=(items.get(category) for category in GEAR_CATEGORIES)
    power=gear_stat(drill.image,drill.level,'drill') if drill else 0
    armor=gear_stat(suit.image,suit.level,'armor') if suit else 2
    capacity=gear_stat(oxygen.image,oxygen.level,'oxygen') if oxygen else 0
    drain=gear_stat(oxygen.image,oxygen.level,'drain') if oxygen else 1
    protection=rank(suit.image)+min(MAX_ENHANCEMENT,max(0,suit.level or 0))/3 if suit else 0
    seconds=(45+planet.danger*8)/(1+.25*power)/(1+capacity/drain/100*.1)/(1+protection*.03)
    quantity=5+int(protection)
    ratios=(power/gear_stat(target,level,'drill'),
            gear_stat(target,level,'armor')/armor if suit else 0,
            (capacity/drain)/(gear_stat(target,level,'oxygen')/gear_stat(target,level,'drain')))
    weak=tuple(category for category,ratio in zip(GEAR_CATEGORIES,ratios) if ratio<1-1e-9)
    weakest=min(range(3),key=lambda index:ratios[index])
    adequacy=min(1,max(0,min(ratios)))
    safe=seconds*adequacy*adequacy
    # Keep enough oxygen for the exposed walk back to the landing craft.
    oxygen_budget=max(0,capacity/(drain*PLANET_OXYGEN[planet.image])-6)
    reason=('드릴 성능 부족','우주복 방어 부족','산소 장치 부족')[weakest] if weak else ''
    if oxygen_budget<safe:
        safe=oxygen_budget
        reason='귀환용 산소 부족'
    if safe>=seconds-1e-8:
        safe=seconds;reason=''
    return DispatchPlan(seconds,quantity,safe,reason,weak)


def departure_route(index):
    home = MINION_POSITIONS[index]
    return (home, (home[0], 110), (760, 180), (760, 350), DOOR_POSITION)


def delivery_route():
    return (DOOR_POSITION, (520, 370), (500, 180), (255, 180), MATERIAL_STORAGE_POSITION)


def home_route(index):
    home = MINION_POSITIONS[index]
    return (MATERIAL_STORAGE_POSITION, (255, 180), (520, 180), (home[0], 110), home)


def route_duration(route):
    return sum(hypot(end[0] - start[0], end[1] - start[1])
               for start, end in zip(route, route[1:])) / MINION_WALK_SPEED


def route_position(route, elapsed):
    distance = max(0, elapsed) * MINION_WALK_SPEED
    for start, end in zip(route, route[1:]):
        length = hypot(end[0] - start[0], end[1] - start[1])
        if distance <= length:
            ratio = distance / length if length else 1
            return (start[0] + (end[0] - start[0]) * ratio,
                    start[1] + (end[1] - start[1]) * ratio)
        distance -= length
    return route[-1]


@dataclass
class MinionDispatch:
    index: int
    planet: object
    started_at: float
    gather_seconds: float
    quantity: int
    recalled_at: float | None = None
    delivered: bool = False
    forced_return_at: float | None = None
    return_reason: str = ""

    @property
    def door_at(self):
        return self.started_at + route_duration(departure_route(self.index))

    @property
    def gathering_at(self):
        return self.door_at + self.planet.flight_seconds

    @property
    def return_at(self):
        deadlines=[self.gathering_at+self.gather_seconds]
        if self.recalled_at is not None: deadlines.append(self.recalled_at)
        if self.forced_return_at is not None: deadlines.append(self.forced_return_at)
        return min(deadlines)

    @property
    def outcome_reason(self):
        if self.recalled_at is not None and (self.forced_return_at is None or self.recalled_at < self.forced_return_at):
            return '직접 귀환'
        return self.return_reason or '채집 완료'

    def return_label(self, now):
        if (self.forced_return_at is not None and self.return_at==self.forced_return_at
                and now>=self.return_at):
            return '조기 귀환 · '+self.return_reason
        return DISPATCH_LABELS[self.phase(now)]

    @property
    def return_door_at(self):
        return self.return_at + self.planet.flight_seconds

    @property
    def storage_at(self):
        return self.return_door_at + route_duration(delivery_route())

    @property
    def home_at(self):
        return self.storage_at + UNLOAD_SECONDS + route_duration(home_route(self.index))

    def timeline(self):
        return ((self.door_at, 'departing'), (self.gathering_at, 'travelling'),
                (self.return_at, 'gathering'), (self.return_door_at, 'returning'),
                (self.storage_at, 'delivering'), (self.storage_at + UNLOAD_SECONDS, 'unloading'),
                (self.home_at, 'homing'))

    def phase(self, now):
        return next((phase for end, phase in self.timeline() if now < end), 'idle')

    def remaining(self, now):
        return next((max(0, end - now) for end, _ in self.timeline() if now < end), 0)

    def progress(self, now):
        return max(0, min(1, (min(now, self.return_at) - self.gathering_at) / self.gather_seconds))

    def gathered_resources(self, now):
        quantity = int(self.quantity*self.progress(now) + 1e-9)
        return {resource: quantity for resource in self.planet.resources}

    def loot(self):
        return self.gathered_resources(self.return_at)

    def position(self, now):
        phase = self.phase(now)
        if phase == 'departing':
            return route_position(departure_route(self.index), now - self.started_at)
        if phase == 'delivering':
            return route_position(delivery_route(), now - self.return_door_at)
        if phase == 'unloading':
            return MATERIAL_STORAGE_POSITION
        if phase == 'homing':
            return route_position(home_route(self.index), now - self.storage_at - UNLOAD_SECONDS)
        if phase == 'idle':
            return MINION_POSITIONS[self.index]
        return None
