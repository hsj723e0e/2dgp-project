"""Session currency, inventory, and four independent crafting workbenches."""

from dataclasses import dataclass, field
from collections import Counter
from math import isfinite
import random
from time import monotonic

from minions import Minion, MinionDispatch, MINION_PRICES, GEAR_CATEGORIES, plan_dispatch
from exploration import PLANETS, RARE_DROP_COOLDOWNS, MINION_RARE_CHANCE_SCALE, gear_rank

from orders import (
    ADVANCED_EQUIPMENT, CUSTOMER_NAMES, CUSTOMER_WEIGHTS, EARLY_CUSTOMER_WEIGHTS,
    RENTAL_DURATIONS, RENTAL_SUCCESS_RATE, SALE_PRICES, RentalContract, create_order,
)
from workshop import EQUIPMENT, PERSONAL_EQUIPMENT
from gear_balance import MAX_ENHANCEMENT, gear_stat, enhancement_cost, PERSONAL_CHIPS, performance


MATERIAL_PRICES = {"mat_01": 8, "mat_02": 12, "mat_03": 4}
CUSTOMER_INTERVAL = 8
PERSONAL_CORE_COST = 6
PERSONAL_CRAFT_SECONDS = 5.5
PERSONAL_CHIP_COST = 1
PERSONAL_IDS = tuple(entry.image for entry in PERSONAL_EQUIPMENT[:3])
SESSION_DURATION = 20 * 60
INVENTORY_CAPACITY = 9
CHEST_CAPACITY = 28
WORKBENCH_PRICES = (100, 1000, 2000, 5000)
ORDER_BOARD_CORE_COSTS = (0, 5, 10)


@dataclass(frozen=True)
class Recipe:
    ingredients: dict
    seconds: float


# The old 10–30 second crafting times map linearly to 1–10 seconds.
RECIPES = {
    "eq_drill_01": Recipe({"mat_01": 2, "mat_03": 1}, 1),
    "eq_suit_01": Recipe({"mat_01": 3, "mat_03": 2}, 1.9),
    "eq_oxygen_01": Recipe({"mat_01": 2, "mat_03": 2}, 1),
    "eq_drill_02": Recipe({"mat_02": 2, "mat_03": 1}, 2.8),
    "eq_suit_02": Recipe({"mat_02": 3, "mat_03": 2}, 3.7),
    "eq_oxygen_02": Recipe({"mat_02": 2, "mat_03": 2}, 2.8),
    "eq_drill_advanced": Recipe({"mat_01": 2, "mat_02": 3, "mat_03": 2}, 7.3),
    "eq_suit_advanced": Recipe({"mat_01": 3, "mat_02": 4, "mat_03": 3}, 10),
    "eq_oxygen_advanced": Recipe({"mat_01": 2, "mat_02": 3, "mat_03": 3}, 8.2),
}


@dataclass
class OrderBoardSlot:
    unlocked: bool = False
    order: object = None
    next_customer_at: float | None = None


@dataclass(frozen=True)
class CraftJob:
    equipment: str
    ready_at: float


@dataclass
class WorkbenchSlot:
    unlocked: bool = False
    job: CraftJob | None = None
    staged_equipment: str | None = None
    staged_materials: dict = field(default_factory=dict)
    recipe_index: int = 0


@dataclass
class EquipmentUnit:
    identifier: int
    equipment: str
    level: int = 0


@dataclass(frozen=True)
class InventoryItem:
    image: str
    quantity: int = 1
    level: int | None = None
    unit_id: int | None = None


@dataclass(frozen=True)
class SessionResult:
    personal_levels: tuple
    coins: int
    sold_orders: int
    rental_successes: int
    rental_losses: int
    pending_rentals: int
    collected_equipment: int


def transfer_quantity(available, requested):
    if requested is None:
        return available
    if type(requested) is not int or requested < 1:
        return 0
    return min(available, requested)


def basic_upgrade_cost(unit):
    return enhancement_cost(unit.equipment,unit.level)


def personal_upgrade_cost(level):
    return PERSONAL_CHIPS[min(4,max(0,level))]


def rental_success_probability(units):
    average_level = sum(unit.level for unit in units) / len(units) if units else 0
    return min(0.98, RENTAL_SUCCESS_RATE + average_level * 0.02)


class GameState:
    def __init__(self, clock=monotonic, rng=None, session_duration=SESSION_DURATION, starter_equipment=False):
        if session_duration is not None and (not isfinite(session_duration) or session_duration <= 0):
            raise ValueError("Session duration must be a positive finite number")
        self.minions = [Minion(price) for price in MINION_PRICES]
        self.minion_return_pending = False
        self.coins = 100
        self.materials = {name: 0 for name in MATERIAL_PRICES}
        self.equipment = {entry.image: 0 for entry in EQUIPMENT}
        self.equipment_units = {entry.image: [] for entry in EQUIPMENT}
        self.storage_units = {entry.image: [] for entry in EQUIPMENT}
        self.next_unit_id = 1
        self.workbench_slots = [WorkbenchSlot() for _ in WORKBENCH_PRICES]
        self.selected_workbench = 0
        self.clock = clock
        self.rng = rng if rng is not None else random.Random()
        self.session_started_at = self.clock()
        self.session_end_at = (float('inf') if session_duration is None
                               else self.session_started_at + session_duration)
        self.rewards = {"item_chip": 0, "item_core": 0, "item_secret": 0}
        self.resource_storage = {image: 0 for image in (*self.materials, *self.rewards)}
        self.personal_equipment = {equipment: None for equipment in PERSONAL_IDS}
        self.personal_jobs = {}
        self.rare_next_at = {"item_chip": self.clock(), "item_core": self.clock()}
        self.rentals = []
        self.sale_boost_until = 0.0
        self.rental_guarantee_windows = []
        self.customer_effect_notices = {}
        self.order_boards = [OrderBoardSlot(unlocked=index == 0) for index in range(3)]
        self.selected_order_board = 0
        self.current_order = create_order(1, "npc_novice", self.rng)
        self.next_order_id = 2
        self.next_customer_at = None
        self.result = None
        self.sold_order_count = 0
        self.collected_equipment_count = 0
        if starter_equipment:
            self.resource_storage.update(mat_01=8, mat_03=6)
            for entry in EQUIPMENT[:3]:
                self.add_equipment(entry.image, 1)

    @property
    def current_order(self):
        return self.order_boards[self.selected_order_board].order

    @current_order.setter
    def current_order(self, value):
        self.order_boards[self.selected_order_board].order = value

    @property
    def next_customer_at(self):
        return self.order_boards[self.selected_order_board].next_customer_at

    @next_customer_at.setter
    def next_customer_at(self, value):
        self.order_boards[self.selected_order_board].next_customer_at = value

    def unlock_order_board(self, index):
        if self.session_over:
            return False, '운영 시간이 종료되었습니다.'
        if type(index) is not int or not 0 <= index < len(self.order_boards):
            return False, '추가 게시판을 선택하세요.'
        board = self.order_boards[index]
        if board.unlocked:
            return False, '이미 해제한 게시판입니다.'
        cost = ORDER_BOARD_CORE_COSTS[index]
        if self.rewards['item_core'] < cost:
            return False, '가방의 고출력 코어가 부족합니다.'
        self.rewards['item_core'] -= cost
        board.unlocked = True
        board.next_customer_at = self.clock()
        self.update_customers()
        return True, '추가 주문 게시판을 해제했습니다.'

    @property
    def job(self):
        return self.workbench_slots[self.selected_workbench].job

    @job.setter
    def job(self, value):
        self.workbench_slots[self.selected_workbench].job = value

    @property
    def staged_equipment(self):
        return self.workbench_slots[self.selected_workbench].staged_equipment

    @staged_equipment.setter
    def staged_equipment(self, value):
        self.workbench_slots[self.selected_workbench].staged_equipment = value

    @property
    def staged_materials(self):
        return self.workbench_slots[self.selected_workbench].staged_materials

    @property
    def reserved_craft_materials(self):
        reserved = Counter()
        for slot in self.workbench_slots:
            reserved.update(slot.staged_materials)
        return reserved

    def unlock_workbench(self, index):
        if self.session_over:
            return False, '운영 시간이 종료되었습니다.'
        if type(index) is not int or not 0 <= index < len(self.workbench_slots):
            return False, '작업대 슬롯을 선택하세요.'
        slot = self.workbench_slots[index]
        if slot.unlocked:
            return False, '이미 잠금 해제된 작업대입니다.'
        price = WORKBENCH_PRICES[index]
        if self.coins < price:
            return False, '코인이 부족합니다.'
        self.coins -= price
        slot.unlocked = True
        return True, f'작업대 {index+1} 잠금 해제 완료'

    def select_workbench(self, index):
        if type(index) is not int or not 0 <= index < len(self.workbench_slots):
            return False
        self.selected_workbench = index
        return True

    def clear_all_craft_materials(self):
        for slot in self.workbench_slots:
            for material, quantity in tuple(slot.staged_materials.items()):
                self.resource_inventory(material)[material] += quantity
            slot.staged_materials.clear()
            slot.staged_equipment = None

    def buy_minion(self, index):
        if self.session_over:
            return False, '운영 시간이 종료되었습니다.'
        if type(index) is not int or not 0 <= index < len(self.minions):
            return False, '미니언을 선택하세요.'
        minion = self.minions[index]
        if minion.owned:
            return False, '이미 구매한 미니언입니다.'
        if self.coins < minion.price:
            return False, '코인이 부족합니다.'
        self.coins -= minion.price
        minion.owned = True
        return True, f'미니언 {index + 1}을 구매했습니다.'

    def start_minion_dispatch(self, index, planet):
        self.update_minion_dispatches()
        if self.session_over:
            return False, '운영 시간이 종료되었습니다.'
        if type(index) is not int or not 0 <= index < len(self.minions) or not self.minions[index].owned:
            return False, '구매한 미니언을 선택하세요.'
        if planet not in PLANETS:
            return False, '목적지를 선택하세요.'
        minion = self.minions[index]
        if minion.dispatch is not None:
            return False, '이미 파견 중인 미니언입니다.'
        items = minion.equipped_items(self)
        plan = plan_dispatch(items,planet)
        mission = MinionDispatch(index,planet,self.clock(),plan.gather_seconds,plan.quantity)
        if plan.early:
            mission.forced_return_at=mission.gathering_at+plan.safe_seconds
            mission.return_reason=plan.reason
        minion.dispatch=mission
        minion.last_dispatch=None
        return True, f'미니언 {index + 1} · {planet.name} 파견 출발'

    def recall_minion(self, index):
        if self.session_over or type(index) is not int or not 0 <= index < len(self.minions):
            return False, '귀환할 미니언을 선택하세요.'
        mission = self.minions[index].dispatch
        if mission is None or mission.phase(self.clock()) != 'gathering':
            return False, '채집 중인 미니언을 선택하세요.'
        mission.recalled_at = self.clock()
        return True, '미니언이 현재까지 채집한 자원을 가지고 귀환합니다.'

    def update_minion_dispatches(self):
        if self.result is not None:
            return
        now = self.effective_time
        active = sorted((minion for minion in self.minions if minion.dispatch is not None),
                        key=lambda minion: minion.dispatch.storage_at)
        for minion in active:
            mission = minion.dispatch
            if not mission.delivered and now >= mission.storage_at:
                for resource, quantity in mission.loot().items():
                    self.resource_storage[resource] += quantity
                if mission.progress(mission.return_at) >= 1:
                    self.try_rare_drop(mission.planet, to_storage=True, chance_scale=MINION_RARE_CHANCE_SCALE, at=mission.storage_at)
                mission.delivered = True
            if now >= mission.home_at:
                minion.last_dispatch = mission
                minion.dispatch = None
                self.minion_return_pending = True

    def try_rare_drop(self, planet, to_storage=False, chance_scale=1.0, at=None):
        """Award one bonus; player and dispatch discoveries share a cooldown.

        Rentals are the primary supply and do not consume this cooldown.
        Historical dispatch deliveries must use their actual storage arrival time.
        """
        resource = planet.rare_resource
        now = self.effective_time if at is None else at
        if (self.result is not None or resource is None or now > self.effective_time
                or now < self.rare_next_at[resource]):
            return None
        if not to_storage and (self.session_over or
                (self.rewards[resource] == 0 and resource not in self.reserved_craft_materials
                 and self.inventory_free == 0)):
            return None
        if self.rng.random() >= planet.rare_chance*chance_scale:
            return None
        if to_storage:
            self.resource_storage[resource] += 1
        elif not self.receive_resource(resource, 1):
            return None
        self.rare_next_at[resource] = now + RARE_DROP_COOLDOWNS[resource]
        return resource

    def equip_minion(self, index, item):
        if self.session_over:
            return False, '운영 시간이 종료되었습니다.'
        if type(index) is not int or not 0 <= index < len(self.minions) or not self.minions[index].owned:
            return False, '먼저 미니언을 구매하세요.'
        if self.minions[index].dispatch is not None:
            return False, '파견 중에는 미니언 장비를 변경할 수 없습니다.'
        parts = item.image.split('_')
        if len(parts) < 3 or parts[0] != 'eq' or parts[1] not in GEAR_CATEGORIES:
            return False, '드릴·우주복·산소 장치만 착용할 수 있습니다.'
        if item not in self.inventory_items():
            return False, '가방에 있는 장비를 선택하세요.'
        minion = self.minions[index]
        category = parts[1]
        previous = minion.equipped_items(self).get(category)
        if item.unit_id is not None:
            unit = next(unit for unit in self.available_units(item.image)
                        if unit.identifier == item.unit_id)
            self.take_units((unit,))
        minion.loadout[category] = item
        if previous is not None and previous.unit_id is not None:
            self.return_units((EquipmentUnit(previous.unit_id, previous.image, previous.level),))
        return True, '미니언에게 장비를 착용시켰습니다.'

    def unequip_minion(self, index, category):
        if self.session_over or type(index) is not int or not 0 <= index < len(self.minions):
            return False, '장비를 해제할 수 없습니다.'
        minion = self.minions[index]
        if minion.dispatch is not None:
            return False, '파견 중에는 미니언 장비를 변경할 수 없습니다.'
        item = minion.equipped_items(self).get(category)
        if item is None:
            return False, '착용한 장비가 없습니다.'
        if self.inventory_free == 0:
            return False, '가방이 가득 찼습니다. 빈칸을 만든 뒤 해제하세요.'
        del minion.loadout[category]
        if item.unit_id is not None:
            self.return_units((EquipmentUnit(item.unit_id, item.image, item.level),))
        return True, '미니언의 장비를 가방으로 돌려받았습니다.'

    @property
    def minion_personal_equipment(self):
        return {item.image for minion in self.minions for item in minion.loadout.values()
                if item.unit_id is None}

    @property
    def session_remaining(self):
        return max(0.0, self.session_end_at - self.clock())

    @property
    def session_over(self):
        return self.result is not None or self.clock() >= self.session_end_at

    @property
    def effective_time(self):
        return min(self.clock(), self.session_end_at)

    def finish_session(self):
        if self.result is None and self.session_over:
            self.update_minion_dispatches()
            self.clear_all_craft_materials()
            self.update_crafting()
            self.update_rentals()
            self.result = SessionResult(
                personal_levels=tuple(self.personal_equipment.items()),
                coins=self.coins,
                sold_orders=self.sold_order_count,
                rental_successes=sum(contract.status == "success" for contract in self.rentals),
                rental_losses=sum(contract.status == "lost" for contract in self.rentals),
                pending_rentals=sum(contract.status in ("active", "returning") for contract in self.rentals),
                collected_equipment=self.collected_equipment_count,
            )
        return self.result

    def apply_cheat(self):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        self.coins = 99999
        resources = (*MATERIAL_PRICES, "item_chip", "item_core")
        missing = [image for image in resources
                   if self.resource_inventory(image)[image] == 0 and image not in self.reserved_craft_materials]
        needed = max(0, len(missing) - self.inventory_free)
        units = [unit for equipment in self.equipment for unit in self.available_units(equipment)]
        to_store = units[:min(needed, max(0, CHEST_CAPACITY - self.chest_used))]
        if len(to_store) < needed:
            for material in resources:
                if material not in missing:
                    self.resource_inventory(material)[material] = 999
            return False, "F10 · 코인·기존 재료 충전 / 보관함 공간 부족"
        self.take_units(to_store)
        for unit in to_store:
            self.storage_units[unit.equipment].append(unit)
        for material in resources:
            self.resource_inventory(material)[material] = 999
        return True, "F10 · 코인 99,999 / 기본·희귀 재료 각각 999 적용"

    @property
    def inventory_used(self):
        material_slots = sum(quantity > 0 or self.reserved_craft_materials.get(image, 0) > 0
                             for image, quantity in self.materials.items())
        return (material_slots + sum(quantity > 0 or image in self.reserved_craft_materials
                                   for image, quantity in self.rewards.items())
                + sum(self.equipment.values())
                + sum(level is not None and image not in self.minion_personal_equipment
                      for image, level in self.personal_equipment.items()))

    @property
    def inventory_free(self):
        # Staged ingredients retain their space until crafting starts, so cancellation always fits.
        return max(0, INVENTORY_CAPACITY - self.inventory_used)

    def inventory_items(self):
        items = []
        for image, quantity in self.materials.items():
            if quantity > 0:
                items.append(InventoryItem(image, quantity))
        for image in self.equipment:
            items.extend(InventoryItem(image, level=unit.level, unit_id=unit.identifier)
                         for unit in self.available_units(image))
        for image, quantity in self.rewards.items():
            if quantity > 0:
                items.append(InventoryItem(image, quantity))
        for image, level in self.personal_equipment.items():
            if level is not None and image not in self.minion_personal_equipment:
                items.append(InventoryItem(image, level=level))
        return tuple(items)

    @property
    def chest_used(self):
        return sum(map(len, self.storage_units.values()))

    def chest_items(self, equipment=None):
        groups = self.storage_units.values() if equipment is None else (self.storage_units[equipment],)
        return tuple(InventoryItem(unit.equipment, level=unit.level, unit_id=unit.identifier)
                     for group in groups for unit in group)

    def store_equipment(self, equipment, unit_id, quantity=1):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if equipment not in self.storage_units:
            return False, "진열대에는 판매·대여용 장비만 보관할 수 있습니다."
        unit = next((unit for unit in self.available_units(equipment)
                     if unit.identifier == unit_id), None)
        if unit is None:
            return False, "가방에 있는 거래용 장비를 선택하세요."
        if self.chest_used >= CHEST_CAPACITY:
            return False, "보관함 28칸이 가득 찼습니다."
        units = [unit] + [other for other in self.available_units(equipment) if other.identifier != unit_id]
        count = min(transfer_quantity(len(units), quantity), CHEST_CAPACITY - self.chest_used)
        if count < 1:
            return False, "이동할 장비 수량이 없습니다."
        moved = units[:count]
        self.take_units(moved)
        self.storage_units[equipment].extend(moved)
        return True, f"장비 {count}개를 보관했습니다."

    def withdraw_equipment(self, equipment, unit_id, quantity=1):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if equipment not in self.storage_units:
            return False, "존재하지 않는 보관함입니다."
        unit = next((unit for unit in self.storage_units[equipment]
                     if unit.identifier == unit_id), None)
        if unit is None:
            return False, "꺼낼 장비가 없습니다."
        if self.inventory_free == 0:
            return False, "가방 9칸이 가득 찼습니다."
        units = [unit] + [other for other in self.storage_units[equipment] if other.identifier != unit_id]
        count = min(transfer_quantity(len(units), quantity), self.inventory_free)
        if count < 1:
            return False, "이동할 장비 수량이 없습니다."
        moved = units[:count]
        self.return_units(moved)
        for other in moved:
            self.storage_units[equipment].remove(other)
        return True, f"장비 {count}개를 가방으로 옮겼습니다."

    def resource_inventory(self, image):
        return self.materials if image in self.materials else self.rewards

    def receive_resource(self, image, quantity):
        if self.session_over or image not in self.resource_storage or type(quantity) is not int or quantity < 1:
            return False
        if image == 'item_secret':
            self.activate_customer_effect('rental_guarantee', self.effective_time)
            return True
        inventory = self.resource_inventory(image)
        if inventory[image] == 0 and image not in self.reserved_craft_materials and self.inventory_free == 0:
            return False
        inventory[image] += quantity
        return True

    def store_resource(self, image, quantity=None):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if image not in self.resource_storage:
            return False, "재료와 보상 아이템만 보관할 수 있습니다."
        inventory = self.resource_inventory(image)
        quantity = transfer_quantity(inventory[image], quantity)
        if quantity == 0:
            return False, "보관할 아이템이 없습니다."
        self.resource_storage[image] += quantity
        inventory[image] -= quantity
        return True, f"{quantity}개를 보관했습니다."

    def withdraw_resource(self, image, quantity=None):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if image not in self.resource_storage:
            return False, "재료와 보상 아이템만 꺼낼 수 있습니다."
        quantity = transfer_quantity(self.resource_storage[image], quantity)
        if quantity == 0:
            return False, "꺼낼 아이템이 없습니다."
        if image == 'item_secret':
            self.receive_resource(image, quantity)
            self.resource_storage[image] -= quantity
            return True, '수상한 상자를 열었습니다. 60초 동안 대여 성공률 100%'
        inventory = self.resource_inventory(image)
        if inventory[image] == 0 and image not in self.reserved_craft_materials and self.inventory_free == 0:
            return False, "가방 9칸이 가득 찼습니다."
        inventory[image] += quantity
        self.resource_storage[image] -= quantity
        return True, f"{quantity}개를 가방으로 옮겼습니다."

    def new_equipment_unit(self, equipment):
        unit = EquipmentUnit(self.next_unit_id, equipment)
        self.next_unit_id += 1
        return unit

    def available_units(self, equipment):
        units = self.equipment_units[equipment]
        count = self.equipment[equipment]
        # Count-only inventories created by earlier callers become +0 units.
        while len(units) < count:
            units.append(self.new_equipment_unit(equipment))
        del units[count:]
        return tuple(units)

    def add_equipment(self, equipment, quantity):
        if equipment not in self.equipment or type(quantity) is not int or quantity < 0:
            return False
        if quantity > self.inventory_free:
            return False
        self.available_units(equipment)
        self.equipment[equipment] += quantity
        self.available_units(equipment)
        return True

    def order_units(self, order, unit_ids=None):
        available = {}
        defaults = []
        for equipment, quantity in order.requirements:
            units = self.available_units(equipment)
            available.update((unit.identifier, unit) for unit in units)
            defaults.extend(units[:quantity])
        if unit_ids is None:
            return tuple(defaults)
        if len(unit_ids) != order.quantity or len(set(unit_ids)) != len(unit_ids):
            raise ValueError("요청 수량에 맞게 서로 다른 장비를 선택하세요.")
        if any(identifier not in available for identifier in unit_ids):
            raise ValueError("선택한 장비를 현재 사용할 수 없습니다.")
        units = tuple(available[identifier] for identifier in unit_ids)
        if Counter(unit.equipment for unit in units) != Counter(dict(order.requirements)):
            raise ValueError("주문에서 요구한 종류의 장비를 선택하세요.")
        return units

    def take_units(self, units):
        for unit in units:
            self.equipment_units[unit.equipment].remove(unit)
            self.equipment[unit.equipment] -= 1

    def return_units(self, units):
        if len(units) > self.inventory_free:
            return False
        for unit in units:
            self.available_units(unit.equipment)
            self.equipment_units[unit.equipment].append(unit)
            self.equipment[unit.equipment] += 1
        return True

    def basic_upgrade_status(self, equipment, unit_id):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if equipment not in self.equipment:
            return False, "강화할 수 없는 장비입니다."
        unit = next((item for item in self.available_units(equipment) if item.identifier == unit_id), None)
        if unit is None:
            return False, "강화할 보유 장비를 선택하세요."
        if unit.level >= MAX_ENHANCEMENT:
            return False, "최대 강화 단계입니다."
        if self.coins < basic_upgrade_cost(unit):
            return False, "코인이 부족합니다."
        return True, ""

    def enhance_basic(self, equipment, unit_id):
        available, reason = self.basic_upgrade_status(equipment, unit_id)
        if not available:
            return False, reason
        unit = next(item for item in self.available_units(equipment) if item.identifier == unit_id)
        self.coins -= basic_upgrade_cost(unit)
        unit.level += 1
        return True, f"선택한 장비를 +{unit.level}로 강화했습니다."

    def personal_recipe(self, equipment):
        category = equipment.split('_')[1]
        return (f'eq_{category}_01', f'eq_{category}_02', f'eq_{category}_advanced')

    def personal_craft_status(self, equipment, unit_ids=None):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if equipment not in self.personal_equipment:
            return False, "제작할 수 없는 개인 장비입니다."
        if self.personal_equipment[equipment] is not None:
            return False, "이미 보유한 개인 장비입니다."
        if equipment in self.personal_jobs:
            return False, "제작 중이거나 완성품이 회수를 기다리고 있습니다."
        if self.rewards["item_core"] < PERSONAL_CORE_COST:
            return False, "고출력 코어가 부족합니다."
        recipe = self.personal_recipe(equipment)
        if any(self.equipment[image] < 1 for image in recipe):
            return False, "같은 종류의 초급·중급·에픽 장비가 각각 1개 필요합니다."
        if unit_ids is not None:
            from orders import Order
            try:
                self.order_units(Order(0, '', tuple((image, 1) for image in recipe)), unit_ids)
            except ValueError as error:
                return False, str(error)
        return True, ""

    def craft_personal(self, equipment, unit_ids=None):
        available, reason = self.personal_craft_status(equipment, unit_ids)
        if not available:
            return False, reason
        from orders import Order
        order = Order(0, '', tuple((image, 1) for image in self.personal_recipe(equipment)))
        self.take_units(self.order_units(order, unit_ids))
        self.rewards["item_core"] -= PERSONAL_CORE_COST
        self.personal_jobs[equipment] = CraftJob(equipment, self.clock()+PERSONAL_CRAFT_SECONDS)
        return True, f"개인 최상급 장비 제작을 시작했습니다. · {PERSONAL_CRAFT_SECONDS:g}초"

    def update_personal_crafting(self):
        if self.result is not None:
            return None
        completed = None
        for equipment, job in sorted(tuple(self.personal_jobs.items()), key=lambda pair: pair[1].ready_at):
            if job.ready_at <= self.effective_time and self.inventory_free > 0:
                self.personal_equipment[equipment] = 0
                self.collected_equipment_count += 1
                del self.personal_jobs[equipment]
                if completed is None:
                    completed = equipment
        return completed

    def personal_upgrade_status(self, equipment):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if equipment not in self.personal_equipment or self.personal_equipment[equipment] is None:
            return False, "먼저 개인 장비를 제작하세요."
        if self.personal_equipment[equipment] >= MAX_ENHANCEMENT:
            return False, "최대 강화 +5에 도달했습니다."
        if self.rewards["item_chip"] < personal_upgrade_cost(self.personal_equipment[equipment]):
            return False, "정밀제어칩이 부족합니다."
        if self.coins < enhancement_cost(equipment,self.personal_equipment[equipment]):
            return False, '강화할 코인이 부족합니다.'
        return True, ""

    def enhance_personal(self, equipment):
        available, reason = self.personal_upgrade_status(equipment)
        if not available:
            return False, reason
        self.coins -= enhancement_cost(equipment,self.personal_equipment[equipment])
        self.rewards["item_chip"] -= personal_upgrade_cost(self.personal_equipment[equipment])
        self.personal_equipment[equipment] += 1
        return True, f"개인 장비를 +{self.personal_equipment[equipment]}로 강화했습니다."

    def personal_performance(self, equipment):
        level = self.personal_equipment[equipment]
        return None if level is None else performance(equipment,level)

    @property
    def next_customer_in(self):
        if self.current_order is not None or self.next_customer_at is None:
            return 0.0
        return max(0.0, self.next_customer_at - self.clock())

    def update_customers(self):
        if self.session_over:
            return
        elapsed = self.effective_time-self.session_started_at
        if elapsed < 180:
            pool = tuple(self.equipment)[:3]
        elif elapsed < 480:
            pool = tuple(self.equipment)[:6]
        else:
            pool = tuple(self.equipment)
        chances = EARLY_CUSTOMER_WEIGHTS if elapsed < 180 else CUSTOMER_WEIGHTS
        weights = tuple(chances[customer] for customer in CUSTOMER_NAMES)
        for board in self.order_boards:
            if (not board.unlocked or board.order is not None or board.next_customer_at is None
                    or self.clock() < board.next_customer_at):
                continue
            customer = self.rng.choices(tuple(CUSTOMER_NAMES), weights=weights, k=1)[0]
            board.order = create_order(self.next_order_id, customer, self.rng, pool)
            self.next_order_id += 1
            board.next_customer_at = None

    def finish_order(self):
        next_customer_at = self.clock() + CUSTOMER_INTERVAL
        self.current_order = None
        self.next_customer_at = next_customer_at

    def decline_order(self, order_id):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if self.current_order is None or self.current_order.identifier != order_id:
            return False, "이미 처리된 주문입니다."
        self.finish_order()
        return True, "주문을 거절했습니다. 다음 손님을 기다려 주세요."

    def sale_value(self, order):
        total = sum(SALE_PRICES[equipment] * quantity
                    for equipment, quantity in order.requirements)
        if order.customer == 'npc_tourist':
            total = total * 130 // 100
        if self.effective_time < self.sale_boost_until:
            total = total * 120 // 100
        return total

    def order_status(self, order_id, unit_ids=None):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        order = self.current_order
        if not self.order_boards[self.selected_order_board].unlocked:
            return False, "먼저 게시판을 잠금 해제하세요."
        if order is None or order.identifier != order_id:
            return False, "이미 처리된 주문입니다."
        if order.quantity == 0:
            return False, "거래할 장비가 없는 주문입니다."
        if any(name not in self.equipment for name, _ in order.requirements):
            return False, "거래할 수 없는 장비가 포함되어 있습니다."
        if any(self.equipment[name] < quantity for name, quantity in order.requirements):
            return False, "장비 재고가 부족합니다."
        if unit_ids is not None:
            try:
                self.order_units(order, unit_ids)
            except ValueError as error:
                return False, str(error)
        return True, ""

    def sell_order(self, order_id, unit_ids=None):
        available, reason = self.order_status(order_id, unit_ids)
        if not available:
            return False, reason
        order = self.current_order
        coins = self.sale_value(order)
        self.take_units(self.order_units(order, unit_ids))
        self.coins += coins
        self.sold_order_count += 1
        self.finish_order()
        return True, f"판매 완료 · {coins} 코인을 받았습니다."

    def rental_reward(self, order):
        if order.customer == "npc_novice":
            return "item_chip", order.quantity
        if order.customer == "npc_expert":
            advanced_count = sum(quantity for image, quantity in order.requirements if image in ADVANCED_EQUIPMENT)
            return "item_core", order.quantity + advanced_count
        if order.customer == "npc_broker":
            return "sale_boost", 1
        if order.customer == "npc_tourist":
            raise ValueError('우주 관광객은 판매만 가능합니다.')
        if order.customer == "npc_mysterious":
            return "item_secret", 1
        raise ValueError("The information broker has no rental contract")

    def start_rental(self, order_id, unit_ids=None):
        available, reason = self.order_status(order_id, unit_ids)
        if not available:
            return False, reason
        order = self.current_order
        if order.customer == 'npc_tourist':
            return False, '우주 관광객은 판매만 가능합니다.'
        reward_item, reward_amount = self.rental_reward(order)
        units = self.order_units(order, unit_ids)
        contract = RentalContract(
            order=order,
            due_at=self.clock() + RENTAL_DURATIONS[order.customer],
            success_probability=rental_success_probability(units),
            reward_item=reward_item,
            reward_amount=reward_amount,
            units=units,
        )
        self.take_units(units)
        self.rentals.append(contract)
        self.finish_order()
        return True, "대여를 시작했습니다. 대여 현황에서 결과를 확인하세요."

    def activate_customer_effect(self, kind, at):
        if kind == 'sale_boost':
            self.sale_boost_until = max(self.sale_boost_until, at + 60)
        elif kind == 'rental_guarantee':
            windows = sorted((*self.rental_guarantee_windows, (at, at + 60)))
            merged = []
            for start, end in windows:
                if merged and start <= merged[-1][1]:
                    merged[-1] = (merged[-1][0], max(merged[-1][1], end))
                else:
                    merged.append((start, end))
            self.rental_guarantee_windows = merged
        else:
            raise ValueError('Unknown customer effect')
        if at + 60 > self.effective_time:
            self.customer_effect_notices[kind] = self.clock()

    def customer_effect_remaining(self, kind):
        until = self.sale_boost_until if kind == 'sale_boost' else (
            self.rental_guarantee_windows[-1][1] if self.rental_guarantee_windows else 0)
        return max(0.0, until - self.effective_time)

    def guaranteed_rental_at(self, at):
        return any(start <= at < end for start, end in self.rental_guarantee_windows)

    def update_rentals(self):
        if self.result is not None:
            return
        now = self.effective_time
        if self.rewards['item_secret']:
            self.rewards['item_secret'] = 0
            self.activate_customer_effect('rental_guarantee', now)
        contracts = sorted(self.rentals, key=lambda contract: (
            contract.due_at, contract.reward_item != 'item_secret', contract.order.identifier))
        for contract in contracts:
            if contract.status == "active" and now >= contract.due_at:
                if self.guaranteed_rental_at(contract.due_at):
                    contract.success_probability = 1.0
                elif self.rng.random() >= contract.success_probability:
                    contract.status = "lost"
                    continue
                contract.status = "returning"
                if not contract.units:
                    contract.units = tuple(self.new_equipment_unit(equipment)
                                           for equipment, quantity in contract.order.requirements
                                           for _ in range(quantity))
            if contract.status != "returning":
                continue
            if (contract.reward_item in ('sale_boost', 'item_secret')
                    and contract.received_reward < contract.reward_amount):
                kind = 'sale_boost' if contract.reward_item == 'sale_boost' else 'rental_guarantee'
                self.activate_customer_effect(kind, contract.due_at)
                contract.received_reward = contract.reward_amount
            count = min(self.inventory_free, len(contract.units) - contract.returned_count)
            units = contract.units[contract.returned_count:contract.returned_count + count]
            self.return_units(units)
            contract.returned_count += count
            if contract.returned_count < len(contract.units):
                continue
            remaining_reward = contract.reward_amount - contract.received_reward
            if remaining_reward:
                if contract.reward_item == "coins":
                    self.coins += remaining_reward
                    contract.received_reward += remaining_reward
                elif (self.rewards[contract.reward_item] > 0
                        or contract.reward_item in self.reserved_craft_materials or self.inventory_free > 0):
                    self.rewards[contract.reward_item] += remaining_reward
                    contract.received_reward += remaining_reward
            if contract.received_reward == contract.reward_amount:
                contract.status = "success"

    def purchase_status(self, material, quantity):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if material not in MATERIAL_PRICES:
            return False, "구매할 수 없는 재료입니다."
        if type(quantity) is not int or quantity < 1:
            return False, "구매 수량은 1개 이상이어야 합니다."
        cost = MATERIAL_PRICES[material] * quantity
        if self.coins < cost:
            return False, "코인이 부족합니다."
        if self.materials[material] == 0 and material not in self.reserved_craft_materials and self.inventory_free == 0:
            return False, "가방의 빈칸이 부족합니다."
        return True, ""

    def purchase(self, material, quantity):
        available, reason = self.purchase_status(material, quantity)
        if not available:
            return False, reason
        self.coins -= MATERIAL_PRICES[material] * quantity
        self.materials[material] += quantity
        return True, f"재료 {quantity}개를 구매했습니다."

    @property
    def remaining(self):
        if self.job is None:
            return 0.0
        return max(0.0, self.job.ready_at - self.clock())

    @property
    def ready_to_collect(self):
        return self.job is not None and self.remaining <= 0

    def stage_craft_material(self, equipment, material):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if not self.workbench_slots[self.selected_workbench].unlocked:
            return False, '작업대 슬롯을 먼저 잠금 해제하세요.'
        if self.job is not None:
            return False, "작업대에서 장비를 제작 중입니다."
        if equipment not in RECIPES or material not in RECIPES[equipment].ingredients:
            return False, "해당 장비에 필요한 재료가 아닙니다."
        if self.staged_equipment not in (None, equipment):
            return False, "기존 조합 재료를 먼저 반환하세요."
        if material in self.staged_materials:
            return True, ""
        required = RECIPES[equipment].ingredients[material]
        inventory = self.resource_inventory(material)
        if inventory[material] < required:
            return False, "재료가 부족합니다."
        inventory[material] -= required
        self.staged_equipment = equipment
        self.staged_materials[material] = required
        return True, ""

    def unstage_craft_material(self, material):
        quantity = self.staged_materials.pop(material, 0)
        if quantity:
            self.resource_inventory(material)[material] += quantity
        if not self.staged_materials:
            self.staged_equipment = None

    def clear_craft_materials(self):
        for material in tuple(self.staged_materials):
            self.unstage_craft_material(material)

    def craft_status(self, equipment):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if equipment not in RECIPES:
            return False, "제작할 수 없는 장비입니다."
        if not self.workbench_slots[self.selected_workbench].unlocked:
            return False, '작업대 슬롯을 먼저 잠금 해제하세요.'
        if self.job is not None:
            if self.ready_to_collect:
                return False, "가방을 비우면 완성품이 자동으로 회수됩니다."
            return False, "작업대에서 장비를 제작 중입니다."
        ingredients = RECIPES[equipment].ingredients
        staged = self.staged_materials if self.staged_equipment == equipment else {}
        if any(self.resource_inventory(name)[name] + staged.get(name, 0) < quantity
               for name, quantity in ingredients.items()):
            return False, "재료가 부족합니다."
        return True, ""

    def start_craft(self, equipment):
        available, reason = self.craft_status(equipment)
        if not available:
            return False, reason
        recipe = RECIPES[equipment]
        ready_at = self.clock() + recipe.seconds
        if self.staged_equipment != equipment:
            self.clear_craft_materials()
        for name, quantity in recipe.ingredients.items():
            self.resource_inventory(name)[name] -= quantity - self.staged_materials.get(name, 0)
        self.staged_materials.clear()
        self.staged_equipment = None
        self.job = CraftJob(equipment, ready_at)
        return True, "제작을 시작했습니다. 완성품은 자동으로 회수됩니다."

    def collect(self):
        if self.session_over:
            return False, "운영 시간이 종료되었습니다."
        if self.job is None:
            return False, "회수할 완성품이 없습니다."
        if not self.ready_to_collect:
            return False, "아직 제작 중입니다."
        self.update_crafting()
        if self.job is not None:
            return False, "가방이 가득 찼습니다. 빈칸이 생기면 자동 회수됩니다."
        return True, "완성된 장비 1개를 회수했습니다."

    def update_crafting(self):
        """Collect every completed slot, ordered by its completion time and slot index."""
        if self.result is not None:
            return None
        completed = self.update_personal_crafting()
        pending = sorted((slot.job.ready_at, index) for index, slot in enumerate(self.workbench_slots)
                         if slot.job is not None and slot.job.ready_at <= self.effective_time)
        for _, index in pending:
            slot = self.workbench_slots[index]
            equipment = slot.job.equipment
            if not self.add_equipment(equipment, 1):
                continue
            self.collected_equipment_count += 1
            slot.job = None
            if completed is None:
                completed = equipment
        return completed
