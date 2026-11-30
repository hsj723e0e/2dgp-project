"""Customer orders generated from the workshop's equipment catalogue."""

from collections import Counter
from dataclasses import dataclass

from workshop import CUSTOMERS, EQUIPMENT


BASIC_EQUIPMENT = tuple(entry.image for entry in EQUIPMENT[:3])
MEDIUM_EQUIPMENT = tuple(entry.image for entry in EQUIPMENT[3:6])
ADVANCED_EQUIPMENT = tuple(entry.image for entry in EQUIPMENT[6:])
EXPERT_EQUIPMENT = MEDIUM_EQUIPMENT + ADVANCED_EQUIPMENT
ALL_EQUIPMENT = BASIC_EQUIPMENT + EXPERT_EQUIPMENT
CUSTOMER_NAMES = {entry.image: entry.name for entry in CUSTOMERS}
SALE_PRICES = {
    "eq_drill_01": 80, "eq_suit_01": 110, "eq_oxygen_01": 90,
    "eq_drill_02": 200, "eq_suit_02": 280, "eq_oxygen_02": 220,
    "eq_drill_advanced": 520, "eq_suit_advanced": 720, "eq_oxygen_advanced": 580,
}
RENTAL_SUCCESS_RATE = 0.90
RENTAL_DURATIONS = {"npc_novice": 45, "npc_expert": 70, "npc_mysterious": 80, "npc_broker": 60}
CUSTOMER_WEIGHTS = {"npc_novice": 40, "npc_expert": 30, "npc_tourist": 15, "npc_broker": 10, "npc_mysterious": 5}
EARLY_CUSTOMER_WEIGHTS = {"npc_novice": 65, "npc_expert": 20, "npc_tourist": 10, "npc_broker": 4, "npc_mysterious": 1}
REWARD_NAMES = {"coins": "코인", "item_chip": "정밀제어칩", "item_core": "고출력 코어", "item_secret": "수상한 상자", "sale_boost": "판매가 1.2배 · 60초"}

INFORMATION_PRICE = 15
MARKET_INTERVAL = 60

@dataclass(frozen=True)
class MarketEvent:
    name: str
    equipment: tuple


MARKET_EVENTS = (
    MarketEvent("소행성 채굴 구역 개방", ("eq_drill_01", "eq_drill_02", "eq_drill_advanced")),
    MarketEvent("우주정거장 외벽 점검", ("eq_suit_01", "eq_suit_02", "eq_oxygen_01", "eq_oxygen_02", "eq_suit_advanced", "eq_oxygen_advanced")),
    MarketEvent("화물선 운항 중단", EXPERT_EQUIPMENT),
)


@dataclass(frozen=True)
class Order:
    identifier: int
    customer: str
    requirements: tuple

    @property
    def quantity(self):
        return sum(quantity for _, quantity in self.requirements)


@dataclass
class RentalContract:
    order: Order
    due_at: float
    success_probability: float
    reward_item: str
    reward_amount: int
    status: str = "active"
    units: tuple = ()
    returned_count: int = 0
    received_reward: int = 0


def create_order(identifier, customer, rng, equipment_pool=None):
    if customer not in CUSTOMER_NAMES:
        raise ValueError(f"Unknown customer: {customer}")
    allowed = ALL_EQUIPMENT if equipment_pool is None else tuple(equipment_pool)
    if customer == "npc_broker":
        requested = rng.choices(allowed, k=rng.randint(1, 2))
    elif customer in ("npc_novice", "npc_expert"):
        category = BASIC_EQUIPMENT if customer == "npc_novice" else EXPERT_EQUIPMENT
        pool = tuple(equipment for equipment in category if equipment in allowed)
        if not pool:
            pool = allowed
        if not pool:
            raise ValueError('No eligible equipment for this customer')
        requested = rng.choices(pool, k=rng.randint(1, 2))
    elif customer == "npc_tourist":
        requested = rng.choices(allowed, k=4)
    else:
        requested = rng.sample(allowed, k=min(4, len(allowed)))
    counts = Counter(requested)
    requirements = tuple((equipment, counts[equipment]) for equipment in ALL_EQUIPMENT if counts[equipment])
    return Order(identifier, customer, requirements)
