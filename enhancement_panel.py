"""Basic equipment enhancement and personal equipment at the enhancement station."""

from personal_forge import PersonalForge
from dataclasses import dataclass
from math import cos, sin, pi

import sdl2

from customer_board import contains
from game_state import MAX_ENHANCEMENT, basic_upgrade_cost
from soundscape import play_cue
from inventory_panel import draw_grid, slot_bounds
from ui import draw_item_icon, CYAN, GOLD, INK, MUTED, fill_rect, quantity_badge
from workshop import EQUIPMENT, PERSONAL_EQUIPMENT, WIDTH, HEIGHT


MODES = ("basic", "personal")
TABS = ((275, 520, 625, 554), (654, 520, 1005, 554))
CLOSE = (280, 116, 520, 180)
ACTION = (708, 116, 948, 180)
BASIC_INVENTORY_ORIGIN = (308, 472)
HAMMER_IMPACT_TIME = 0.8
ENHANCEMENT_ANIMATION_TIME = 2.1


@dataclass(frozen=True)
class EnhancementAnimation:
    previous_level: int
    started_at: float


def hammer_pose(age):
    if age <= HAMMER_IMPACT_TIME:
        t = max(0, age/HAMMER_IMPACT_TIME)
        points = ((1140, 150), (1240, 700), (980, 690), (816, 438))
        x = (1-t)**3*points[0][0]+3*(1-t)**2*t*points[1][0]+3*(1-t)*t*t*points[2][0]+t**3*points[3][0]
        y = (1-t)**3*points[0][1]+3*(1-t)**2*t*points[1][1]+3*(1-t)*t*t*points[2][1]+t**3*points[3][1]
        return x, y, -0.9*(1-t)+0.2*sin(pi*t), min(1, t*5)
    recovery = max(0, min(1, (age-HAMMER_IMPACT_TIME-0.07)/0.55))
    return 816+190*recovery, 438+150*recovery, -0.6*recovery, 1-recovery



class EnhancementPanel:
    def __init__(self, game):
        self.game = game
        self.forge = PersonalForge(self)
        self.reset()

    def reset(self):
        self.forge.reset()
        self.mode = "basic"
        self.selected_entry = 0
        self.selected_unit_id = None
        self.animation = None
        self.impact_played = False

    @property
    def animation_age(self):
        return max(0, self.game.state.clock()-self.animation.started_at) if self.animation else 0

    @property
    def animating(self):
        return self.animation is not None and self.animation_age < ENHANCEMENT_ANIMATION_TIME

    def update_animation(self):
        if self.animation is None:
            return
        age = self.animation_age
        if age >= ENHANCEMENT_ANIMATION_TIME:
            self.animation = None
        elif age >= HAMMER_IMPACT_TIME and not self.impact_played:
            self.impact_played = True
            play_cue(self.game, "upgrade_hammer")

    @property
    def entries(self):
        if self.mode == "basic":
            return EQUIPMENT
        if self.mode == "personal":
            return PERSONAL_EQUIPMENT[:3]
        return PERSONAL_EQUIPMENT[:3]

    @property
    def entry(self):
        return self.entries[self.selected_entry]

    @property
    def selected_unit(self):
        for equipment in EQUIPMENT:
            for unit in self.game.state.available_units(equipment.image):
                if unit.identifier == self.selected_unit_id:
                    return unit
        return None

    def select_mode(self, mode):
        if self.animating:
            return
        self.forge.reset()
        self.mode = mode
        self.selected_entry = 0
        self.selected_unit_id = None
        self.game.feedback = ""

    def select_entry(self, index):
        if self.animating:
            return
        self.forge.reset()
        self.selected_entry = index % len(self.entries)
        self.selected_unit_id = None
        self.game.feedback = ""

    def handle_key(self, key):
        self.update_animation()
        if key == sdl2.SDLK_SPACE:
            self.perform_action()
            return
        if self.animating:
            return
        if key == sdl2.SDLK_TAB:
            self.select_mode(MODES[(MODES.index(self.mode) + 1) % len(MODES)])
        elif self.mode != "basic" and key in (sdl2.SDLK_UP, sdl2.SDLK_w):
            self.select_entry(self.selected_entry - 1)
        elif self.mode != "basic" and key in (sdl2.SDLK_DOWN, sdl2.SDLK_s):
            self.select_entry(self.selected_entry + 1)

    def handle_click(self, x, y):
        if self.mode == 'personal' and not contains((760, 116, 1000, 162), x, y) and not any(contains(tab, x, y) for tab in TABS):
            self.forge.handle_click(x, y)
            return
        if contains((760, 116, 1000, 162) if self.mode == 'personal' else CLOSE, x, y):
            self.game.close_panel()
        elif contains(ACTION, x, y):
            self.perform_action()
        elif self.animating:
            return
        else:
            for mode, bounds in zip(MODES, TABS):
                if contains(bounds, x, y):
                    self.select_mode(mode)
                    return
            if self.mode == "basic":
                for index, item in enumerate(self.game.state.inventory_items()):
                    if contains(slot_bounds(BASIC_INVENTORY_ORIGIN, index, 3), x, y):
                        if item.unit_id is not None:
                            self.selected_unit_id = item.unit_id
                            self.game.feedback = ""
                        return
            elif 275 <= x <= 610:
                for index in range(len(self.entries)):
                    row_y = 478 - index * 52
                    if row_y - 24 <= y <= row_y + 24:
                        self.select_entry(index)
                        break

    def perform_action(self):
        self.update_animation()
        if self.mode == "basic":
            unit = self.selected_unit
            if unit is not None:
                previous_level = unit.level
                self.game.feedback_success, self.game.feedback = self.game.state.enhance_basic(unit.equipment, unit.identifier)
                if self.game.feedback_success:
                    play_cue(self.game, "coin")
                    self.animation = EnhancementAnimation(previous_level, self.game.state.clock())
                    self.impact_played = False
        elif self.mode == "personal":
            self.forge.action()

    def draw_note(self, message, color=GOLD):
        fill_rect(280, 48, 720, 32, INK, 245)
        self.game.text(296, 64, message, 15, color)

    def draw_basic(self):
        game, state = self.game, self.game.state
        items = state.inventory_items()
        game.text(278, 493, "캐릭터 인벤토리", 18, MUTED)
        game.text(535, 493, f"{len(items)} / 9", 22, GOLD)
        draw_grid(game, BASIC_INVENTORY_ORIGIN, items, 3, 3,
                  selected_unit_id=self.selected_unit_id)
        game.text(278, 255, "강화할 장비를 클릭하세요.", 18, MUTED)
        unit = self.selected_unit
        if unit is None:
            game.text(654, 380, "가방에서 장비를 선택하세요.", 22, MUTED)
            game.draw_button(ACTION, "코인으로 강화", False)
            return
        entry = next(entry for entry in EQUIPMENT if entry.image == unit.equipment)
        level = unit.level
        shake = sin(self.animation_age*90)*3 if self.animating and 0 <= self.animation_age-HAMMER_IMPACT_TIME < 0.15 else 0
        draw_item_icon(game, unit.equipment, 816+shake, 428, 144, 144)
        game.text(654, 329, entry.name, 22)
        quantity_badge(game, 654, 279, f"+{level}", "현재", CYAN, 144)
        maximum = level == MAX_ENHANCEMENT
        quantity_badge(game, 850, 279, f"+{min(MAX_ENHANCEMENT, level + 1)}", "최대" if maximum else "다음", GOLD, 144)
        if maximum:
            game.text(654, 237, "최대 강화 +5", 18, GOLD)
        else:
            game.text(654, 237, "강화 비용", 18, MUTED)
            fill_rect(755, 218, 112, 36, (53, 45, 30))
            game.text(769, 237, str(basic_upgrade_cost(unit)), 26, GOLD)
            game.text(883, 237, "코인", 18, MUTED)
        available, reason = state.basic_upgrade_status(unit.equipment, unit.identifier)
        game.draw_button(ACTION, '코인으로 강화', available)
        if reason and not game.feedback:
            self.draw_note(reason)

    def draw_upgrade_animation(self):
        if not self.animating:
            return
        age = self.animation_age
        impact_age = age-HAMMER_IMPACT_TIME
        game = self.game
        if impact_age >= 0:
            game.enhancement_effects['level-up'].draw(impact_age+0.28, 816, 380, 1.1)
            game.enhancement_effects['hammer-smash'].draw(impact_age+0.15, 790, 438, 1.15)
            game.surface_effects['hit-spark'].draw(impact_age, 816, 438, 0.9)
            if impact_age > 0.12:
                game.text(754, 486, f'+{self.animation.previous_level+1} 강화 완료', 18, GOLD)
        head_x, head_y, angle, opacity = hammer_pose(age)
        if opacity > 0:
            hammer = game.enhancement_hammer
            sdl2.SDL_SetTextureAlphaMod(hammer.texture, int(opacity*255))
            head_offset = 54
            hammer.composite_draw(angle, '', head_x+sin(angle)*head_offset,
                                  head_y-cos(angle)*head_offset, 144, 180)
            sdl2.SDL_SetTextureAlphaMod(hammer.texture, 255)

    def draw(self):
        self.update_animation()
        game, state = self.game, self.game.state
        fill_rect(0, 44, WIDTH, HEIGHT - 44, INK, 155)
        game.draw_panel_frame()
        game.text(278, 588, "강화 장치", 30)
        for mode, bounds, label in zip(MODES, TABS, ("기본 장비 강화", "개인 최상급 장비")):
            game.draw_button(bounds, label, selected=mode == self.mode)
        fill_rect(275, 510, 730, 2, (61, 87, 103))
        if self.mode == "basic":
            self.draw_basic()
            game.draw_button(CLOSE, "돌아가기")
            if game.feedback:
                self.draw_note(game.feedback, CYAN if game.feedback_success else GOLD)
            self.draw_upgrade_animation()
            return
        self.forge.draw()
        game.draw_button((760, 116, 1000, 162), "돌아가기")
        if game.feedback:
            self.draw_note(game.feedback, CYAN if game.feedback_success else GOLD)
