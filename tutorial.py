"""Guided practice using the workshop's normal controls and transactions."""

from enum import IntEnum
from math import hypot, sin, tau
from time import perf_counter

import sdl2

from airlock import DOOR_BOUNDS, EXIT_BUTTON
from customer_board import CLOSE as CLOSE_BOARD, RENT, RENTAL_INVENTORY_ORIGIN, VIEW_RENTALS
from enhancement_panel import ACTION as UPGRADE, BASIC_INVENTORY_ORIGIN, CLOSE as CLOSE_UPGRADE, TABS
from exploration import GEAR_CATEGORIES, LANDING_POINT, PLANETS
from exploration_panel import LAUNCH, NAV_BUTTON, NAV_CLOSE, planet_bounds
from inventory_panel import (BAG_ORIGIN, CHEST_ORIGIN, CLOSE_BAG, CLOSE_STORAGE,
                             STORAGE_BAG_ORIGIN, contains, resource_slot_bounds, slot_bounds)
from minion_view import minion_bounds

from game_state import RECIPES
from gear_balance import enhancement_cost
from orders import Order
from ui import CYAN, GOLD, INK, MUTED, fill_rect
from workshop import ORDER_SIGN_POSITION, RESOURCE_ITEMS, STATIONS
from workbench_panel import (ACTION_BUTTON, CLOSE_BUTTON, UNLOCK_BUTTON, material_bounds,
                             recipe_bounds, workbench_bounds)


DRILL = "eq_drill_01"
EARTH = PLANETS[2]
FINISH_BUTTON = (869, 681, 1016, 710)
FACILITY_CLOSE = {
    "재료 보관대": CLOSE_STORAGE,
    "작업대": CLOSE_BUTTON,
    "장비 진열대": CLOSE_STORAGE,
    "강화 장치": CLOSE_UPGRADE,
    "주문 게시판": CLOSE_BOARD,
}
RESOURCE_INDEX = {item.image: i for i, item in enumerate(RESOURCE_ITEMS)}


class Step(IntEnum):
    TAKE_MATERIAL = 0
    STORE_MATERIAL = 1
    GET_INGREDIENTS = 2
    UNLOCK = 3
    CRAFT = 4
    STORE_GEAR = 5
    TAKE_GEAR = 6
    ENHANCE = 7
    RENT = 8
    EQUIP = 9
    CHOOSE_EARTH = 10
    LAUNCH = 11
    FLYING = 12
    EXIT_SHIP = 13
    MINE = 14
    RETURN = 15
    MINION = 16
    COMPLETE = 17


# Facility, lesson number, and the action that advances each step.
LESSONS = {
    Step.TAKE_MATERIAL: ("재료 보관대", 1, "재료 보관대에 다가가 E · 재활용 부품 또는 전자회로를 클릭해 꺼내세요."),
    Step.STORE_MATERIAL: ("재료 보관대", 1, "오른쪽 가방에서 방금 꺼낸 재료를 클릭해 다시 보관하세요."),
    Step.GET_INGREDIENTS: ("재료 보관대", 1, "재활용 부품 2개와 전자회로 1개를 꺼내세요."),
    Step.UNLOCK: ("작업대", 2, "작업대에서 E를 누르고 첫 작업대를 100코인으로 해제하세요."),
    Step.CRAFT: ("작업대", 2, f"고철 드릴 선택 → 필요 재료 클릭 → 제작 · {RECIPES[DRILL].seconds:g}초 뒤 자동 회수."),
    Step.STORE_GEAR: ("장비 진열대", 3, "장비 진열대에서 가방의 장비를 클릭해 보관하세요."),
    Step.TAKE_GEAR: ("장비 진열대", 3, "공용 장비 보관함에 넣은 장비를 클릭해 가방으로 꺼내세요."),
    Step.ENHANCE: ("강화 장치", 4, "강화 장치에서 기본 장비를 골라 +1로 강화하세요."),
    Step.RENT: ("주문 게시판", 5, "중앙 게시판에서 대여하기 → 가방의 고철 드릴을 클릭하세요."),
    Step.EQUIP: ("탐사 장비 착용", 6, "R로 인벤토리를 열고 드릴, 우주복, 산소 장치를 클릭하세요."),
    Step.CHOOSE_EARTH: ("행성 항로", 7, "인벤토리를 닫고 우측 상단 행성 항로를 열어 지구를 클릭하세요."),
    Step.LAUNCH: ("행성 항로", 7, "지구가 선택됐습니다. 왼쪽 아래 비행 시작을 클릭하세요."),
    Step.FLYING: ("지구로 이동", 7, "우주선이 지구로 이동 중입니다. 도착하면 중앙 출입문을 이용하세요."),
    Step.EXIT_SHIP: ("지구 도착", 7, "공방 중앙 출입문을 클릭한 뒤 나가기를 누르세요."),
    Step.MINE: ("지구에서 채집", 7, "빛나는 광석 가까이 이동하고, 멈춘 상태로 E를 길게 누르세요."),
    Step.RETURN: ("우주선으로 귀환", 7, "전자회로를 캤습니다. 착륙선 입구로 돌아가 E를 누르세요."),
    Step.MINION: ("미니언 소개", 8, "미니언을 구매해 장비를 착용시키고, 행성에 파견해 자원을 모을 수 있습니다."),
}


class WorkshopTutorial:
    def __init__(self, state):
        self.state = state
        self.step = Step.TAKE_MATERIAL
        self.material_taken = None
        self.material_amount = 0
        self.drill_count = 0
        self.stored_gear_id = None
        self.earth_resources_before = 0
        self.state.current_order = None

    def finish(self):
        self.step = Step.COMPLETE

    @property
    def complete(self):
        return self.step == Step.COMPLETE

    @property
    def practicing_rental(self):
        return self.step == Step.RENT

    @property
    def equipping(self):
        return self.step == Step.EQUIP

    @property
    def allows_navigation(self):
        return self.step in (Step.CHOOSE_EARTH, Step.LAUNCH)

    @property
    def allows_launch(self):
        return self.step == Step.LAUNCH

    @property
    def allows_airlock(self):
        return self.step == Step.EXIT_SHIP

    def select_planet(self, planet):
        if self.allows_navigation and planet == EARTH:
            self.step = Step.LAUNCH
            return True
        return False

    def handle_event(self, event, height):
        if self.step != Step.MINION:
            return False
        if event.type == sdl2.SDL_KEYDOWN and event.key == sdl2.SDLK_RETURN:
            self.finish()
            return True
        if (event.type == sdl2.SDL_MOUSEBUTTONDOWN and event.button == sdl2.SDL_BUTTON_LEFT
                and contains(FINISH_BUTTON, event.x, height - event.y)):
            self.finish()
            return True
        return False

    def allows_station(self, station):
        if self.complete:
            return True
        target = LESSONS[self.step][0]
        if self.equipping and station.name == "장비 진열대":
            return bool(self.missing_gear())
        if station.name == "재료 보관대" and self.step in (Step.UNLOCK, Step.CRAFT):
            return True
        if station.name == "주문 게시판" and station.x != ORDER_SIGN_POSITION[0]:
            return False
        return station.name == target

    def update(self, expedition):
        state = self.state
        if self.step == Step.TAKE_MATERIAL:
            self.material_taken = next((item for item in RECIPES[DRILL].ingredients if state.materials[item]), None)
            if self.material_taken is not None:
                self.material_amount = state.materials[self.material_taken]
                self.step = Step.STORE_MATERIAL
        elif self.step == Step.STORE_MATERIAL and state.materials[self.material_taken] < self.material_amount:
            self.step = Step.GET_INGREDIENTS
        elif self.step == Step.GET_INGREDIENTS:
            if all(state.materials[item] >= count for item, count in RECIPES[DRILL].ingredients.items()):
                self.step = Step.UNLOCK
        elif self.step == Step.UNLOCK and state.workbench_slots[0].unlocked:
            self.drill_count = state.equipment[DRILL]
            self.step = Step.CRAFT
        elif self.step == Step.CRAFT and state.equipment[DRILL] > self.drill_count:
            self.step = Step.STORE_GEAR
        elif self.step == Step.STORE_GEAR and state.chest_used:
            self.stored_gear_id = state.chest_items()[0].unit_id
            self.step = Step.TAKE_GEAR
        elif self.step == Step.TAKE_GEAR:
            if any(item.unit_id == self.stored_gear_id for item in state.inventory_items()):
                state.coins += enhancement_cost(DRILL, 0)
                self.step = Step.ENHANCE
        elif self.step == Step.ENHANCE:
            if any(item.unit_id is not None and item.level > 0 for item in state.inventory_items()):
                board = state.order_boards[0]
                board.order = Order(state.next_order_id, "npc_novice", ((DRILL, 1),))
                state.next_order_id += 1
                self.step = Step.RENT
        elif self.step == Step.RENT and state.rentals:
            self.step = Step.EQUIP
        elif self.step == Step.EQUIP and len(expedition.equipped_items()) == len(GEAR_CATEGORIES):
            self.step = Step.EXIT_SHIP if expedition.planet == EARTH else Step.CHOOSE_EARTH
        elif self.step in (Step.CHOOSE_EARTH, Step.LAUNCH, Step.EXIT_SHIP):
            if expedition.outside:
                self.earth_resources_before = state.materials["mat_03"]
                self.step = Step.MINE
            elif expedition.flying:
                self.step = Step.FLYING
            elif len(expedition.equipped_items()) < len(GEAR_CATEGORIES):
                self.step = Step.EQUIP
        elif self.step == Step.FLYING and expedition.planet == EARTH:
            self.step = Step.EXIT_SHIP
        elif self.step == Step.MINE:
            if expedition.earned["mat_03"]:
                self.step = Step.RETURN
            elif not expedition.outside:
                self.step = Step.EXIT_SHIP
        elif self.step == Step.RETURN and not expedition.outside:
            self.step = (Step.MINION if state.materials["mat_03"] > self.earth_resources_before
                         else Step.EXIT_SHIP)

    def missing_gear(self):
        bag_categories = {item.image.split('_')[1] for item in self.state.inventory_items()
                          if item.image.startswith("eq_")}
        return set(GEAR_CATEGORIES) - bag_categories

    def highlight_bounds(self, game):
        state = self.state
        step = self.step
        bag = state.inventory_items()
        if game.airlock.dialogue:
            return (EXIT_BUTTON,) if step == Step.EXIT_SHIP else ()
        if game.airlock.busy:
            return ()
        if game.inventory_open:
            if step == Step.EQUIP and not self.missing_gear():
                equipped = game.expedition.equipped_items()
                return tuple(slot_bounds(BAG_ORIGIN, i, 3) for i, item in enumerate(bag)
                             if item.image.startswith("eq_") and item.image.split('_')[1] not in equipped)
            return () if game.expedition.outside else (CLOSE_BAG,)
        if game.navigation_open:
            if step == Step.CHOOSE_EARTH:
                return (planet_bounds(PLANETS.index(EARTH)),)
            return (LAUNCH,) if step == Step.LAUNCH else (NAV_CLOSE,)
        station = game.active_station
        if not station:
            if self.allows_navigation:
                return (NAV_BUTTON,)
            if step == Step.EXIT_SHIP:
                return (DOOR_BOUNDS,)
            return ()
        if game.station_opened_at is not None:
            return ()
        target = LESSONS[step][0]
        if step == Step.EQUIP and station.name == "장비 진열대":
            missing = self.missing_gear()
            return tuple(slot_bounds(CHEST_ORIGIN, i, 7)
                         for i, item in enumerate(state.chest_items())
                         if item.image.split('_')[1] in missing) or (CLOSE_STORAGE,)
        if station.name != target:
            return (FACILITY_CLOSE[station.name],)
        if step == Step.TAKE_MATERIAL:
            return tuple(resource_slot_bounds(RESOURCE_INDEX[item]) for item in RECIPES[DRILL].ingredients)
        if step == Step.STORE_MATERIAL:
            return tuple(slot_bounds(STORAGE_BAG_ORIGIN, i, 3)
                         for i, item in enumerate(bag) if item.image == self.material_taken)
        if step == Step.GET_INGREDIENTS:
            return tuple(resource_slot_bounds(RESOURCE_INDEX[item]) for item, count in RECIPES[DRILL].ingredients.items()
                         if state.materials[item] < count)
        if step == Step.UNLOCK:
            return (UNLOCK_BUTTON,) if state.selected_workbench == 0 else (workbench_bounds(0),)
        if step == Step.CRAFT:
            if state.job is not None:
                return ()
            if state.selected_workbench != 0:
                return (workbench_bounds(0),)
            if game.selected_entry != 0:
                return (recipe_bounds(0),)
            return tuple(material_bounds(i) for i, item in enumerate(RECIPES[DRILL].ingredients)
                         if item not in state.staged_materials) or (ACTION_BUTTON,)
        if step == Step.STORE_GEAR:
            return tuple(slot_bounds(STORAGE_BAG_ORIGIN, i, 3) for i, item in enumerate(bag)
                         if item.unit_id is not None)
        if step == Step.TAKE_GEAR:
            return tuple(slot_bounds(CHEST_ORIGIN, i, 7) for i, item in enumerate(state.chest_items())
                         if item.unit_id == self.stored_gear_id)
        if step == Step.ENHANCE:
            if game.enhancement_panel.mode != "basic":
                return (TABS[0],)
            if game.enhancement_panel.selected_unit is not None:
                return (UPGRADE,)
            return tuple(slot_bounds(BASIC_INVENTORY_ORIGIN, i, 3) for i, item in enumerate(bag)
                         if item.unit_id is not None)
        if step == Step.RENT:
            if game.customer_board.show_rentals:
                return (VIEW_RENTALS,)
            if game.customer_board.unit_action == "rent":
                return tuple(slot_bounds(RENTAL_INVENTORY_ORIGIN, i, 3) for i, item in enumerate(bag)
                             if item.image == DRILL)
            return (RENT,)
        return ()

    def draw_targets(self, game, pulse):
        for bounds in self.highlight_bounds(game):
            draw_glint(bounds, pulse)
        if (game.active_station or game.inventory_open or game.navigation_open
                or game.airlock.dialogue or game.airlock.busy):
            return
        if self.step == Step.MINION:
            for i in range(3):
                draw_glint(minion_bounds(i), pulse)
            return
        if self.step == Step.RETURN:
            x, y = LANDING_POINT
            draw_glint((x - 40, y - 18, x + 40, y + 43), pulse)
        elif self.step == Step.MINE:
            nodes = [node for node in game.expedition.nodes if node.remaining > 0 and not node.unstable]
            if not nodes:
                return
            node = min(nodes, key=lambda node: hypot(node.x-LANDING_POINT[0], node.y-LANDING_POINT[1]))
            draw_glint((node.x - 48, node.y - 34, node.x + 48, node.y + 54), pulse)
            x, y = node.x, node.y + 60
        else:
            target = ("장비 진열대" if self.step == Step.EQUIP and self.missing_gear()
                      else LESSONS[self.step][0])
            station = next((station for station in STATIONS if station.name == target), None)
            if station is None:
                return
            x, y = station.x, station.y + (157 if target == "주문 게시판" else 65)
        y += round(13 + 7 * pulse)
        alpha = round(205 + 50 * pulse)
        for tier, width in enumerate((8, 16, 24, 32)):
            fill_rect(x - width / 2, y + tier * 6, width, 6, GOLD, alpha)

    def draw(self, game):
        pulse = (1 + sin(perf_counter() * tau * 1.3)) / 2
        self.draw_targets(game, pulse)
        name, number, instruction = LESSONS[self.step]
        title = f"튜토리얼 {number}/8 · {name}"
        if self.step == Step.CRAFT and any(slot.job and slot.job.equipment == DRILL
                                          for slot in self.state.workbench_slots):
            instruction = "고철 드릴을 제작 중입니다. 완료되면 가방으로 자동 회수됩니다."
        elif self.step == Step.ENHANCE:
            instruction += f" 연습용 {enhancement_cost(DRILL, 0)}코인 지급."
        elif self.step == Step.EQUIP and self.missing_gear():
            instruction = "가방에 없는 장비는 장비 진열대에서 꺼내 착용하세요."
        elif self.step == Step.EQUIP and game.inventory_open:
            instruction = "빛나는 가방 칸에서 드릴, 우주복, 산소 장치를 하나씩 클릭하세요."
        elif self.step == Step.CHOOSE_EARTH and game.navigation_open:
            instruction = "빛나는 지구 카드를 클릭해 목적지를 선택하세요."
        elif self.step == Step.EXIT_SHIP and game.airlock.dialogue:
            instruction = "빛나는 나가기 버튼을 클릭하면 지구에 내립니다."
        elif game.expedition.outside and game.inventory_open:
            instruction = "R 또는 Esc로 가방을 닫고 탐사를 계속하세요."
        # Stay outside the panel headers in the workshop and the oxygen HUD on planets.
        bottom = 72 if game.expedition.outside else 649
        fill_rect(300, bottom, 731, 68, (63, 108, 119))
        fill_rect(301, bottom + 1, 729, 66, INK, 249)
        fill_rect(301, bottom + 1, 4, 66, CYAN)
        game.tutorial_fonts[22].draw(322, bottom + 49, title, CYAN)
        game.tutorial_fonts[18].draw(322, bottom + 20, instruction, (245, 247, 250))
        if self.step == Step.MINION:
            game.draw_button(FINISH_BUTTON, "운영 시작")
            draw_glint(FINISH_BUTTON, pulse)
        else:
            game.tutorial_fonts[18].draw(740, bottom + 49, "F5 다시 시작   F9 건너뛰기", MUTED)


def draw_glint(bounds, pulse):
    left, bottom, right, top = bounds
    gap = round(3 + 3 * pulse)
    alpha = round(200 + 55 * pulse)
    thickness, length = 6, 22
    left, bottom = left - gap, bottom - gap
    right, top = right + gap, top + gap
    for x in (left, right - length):
        for y in (bottom, top - thickness):
            fill_rect(x, y, length, thickness, GOLD, alpha)
    for x in (left, right - thickness):
        for y in (bottom, top - length):
            fill_rect(x, y, thickness, length, GOLD, alpha)
