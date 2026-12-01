"""Personal gear recipe slots and explicit selection of consumed equipment."""
from gear_balance import MAX_ENHANCEMENT, enhancement_cost, performance
from soundscape import play_cue
from inventory_panel import draw_grid, slot_bounds
from game_state import PERSONAL_CORE_COST, PERSONAL_CRAFT_SECONDS, personal_upgrade_cost
from ui import CYAN, GOLD, INK, MUTED, fill_rect, draw_item_icon, quantity_badge
from workshop import PERSONAL_EQUIPMENT, EQUIPMENT

ACTION = (350, 116, 610, 162)
BAG_ORIGIN = (310, 470)
NAMES = {entry.image: entry.name for entry in EQUIPMENT}


def contains(bounds, x, y):
    return bounds[0] <= x <= bounds[2] and bounds[1] <= y <= bounds[3]


def ingredient_bounds(index):
    left = 278 + index % 2 * 214
    bottom = 310 - index // 2 * 80
    return left, bottom, left+200, bottom+70


class PersonalForge:
    def __init__(self, panel):
        self.panel = panel
        self.reset()

    @property
    def game(self):
        return self.panel.game

    @property
    def equipment(self):
        return self.panel.entry.image

    def reset(self):
        self.units = {}
        self.core_loaded = False
        self.choosing = None

    def selected_unit(self, index):
        image = self.game.state.personal_recipe(self.equipment)[index]
        return next((unit for unit in self.game.state.available_units(image)
                     if unit.identifier == self.units.get(index)), None)

    def status(self):
        state = self.game.state
        if any(self.selected_unit(index) is None for index in range(3)) or not self.core_loaded:
            return False, '장비 3개와 코어를 조합 슬롯에 투입하세요.'
        return state.personal_craft_status(self.equipment, tuple(self.units[index] for index in range(3)))

    def action(self):
        state = self.game.state
        upgrading = state.personal_equipment[self.equipment] is not None
        if upgrading:
            success, message = state.enhance_personal(self.equipment)
        else:
            success, message = self.status()
            if success:
                success, message = state.craft_personal(self.equipment, tuple(self.units[i] for i in range(3)))
        self.game.feedback_success, self.game.feedback = success, message
        if success:
            play_cue(self.game, "coin" if upgrading else "craft_hammer")
            self.reset()

    def handle_click(self, x, y):
        state = self.game.state
        if self.choosing is not None:
            if contains((760, 170, 1005, 214), x, y):
                self.choosing = None
                return
            required = state.personal_recipe(self.equipment)[self.choosing]
            for index, item in enumerate(state.inventory_items()):
                if contains(slot_bounds(BAG_ORIGIN, index, 3), x, y):
                    if item.unit_id is not None and item.image == required:
                        self.units[self.choosing] = item.unit_id
                        self.choosing = None
                    return
            return
        if contains(ACTION, x, y):
            self.action()
            return
        for index in range(3):
            if contains((724, 420-index*64, 1030, 478-index*64), x, y):
                self.panel.select_entry(index)
                return
        if state.personal_equipment[self.equipment] is not None or self.equipment in state.personal_jobs:
            return
        for index in range(4):
            if contains(ingredient_bounds(index), x, y):
                if index == 3:
                    self.core_loaded = not self.core_loaded and state.rewards['item_core'] >= PERSONAL_CORE_COST
                elif index in self.units:
                    self.units.pop(index)
                else:
                    self.choosing = index
                return

    def draw(self):
        game, state = self.game, self.game.state
        if self.choosing is not None:
            required = state.personal_recipe(self.equipment)[self.choosing]
            items = state.inventory_items()
            game.text(278, 490, '소모할 장비를 직접 선택하세요.', 18, MUTED)
            eligible = {item.unit_id for item in items if item.unit_id is not None and item.image == required}
            draw_grid(game, BAG_ORIGIN, items, 3, 3, eligible_unit_ids=eligible)
            draw_item_icon(game, required, 780, 425, 96, 96)
            game.text(708, 350, NAMES[required], 18, CYAN)
            game.text(708, 310, '선택한 장비는 제작 시 소모됩니다.', 15, GOLD)
            game.draw_button((760, 170, 1005, 214), '선택 취소')
            return
        game.text(734, 493, '개인 장비 목록', 18)
        for index, entry in enumerate(PERSONAL_EQUIPMENT[:3]):
            bottom = 420-index*64
            fill_rect(724, bottom, 306, 58, (36, 63, 76) if self.equipment == entry.image else (20, 40, 56))
            if self.equipment == entry.image:
                fill_rect(724, bottom, 3, 58, GOLD)
            draw_item_icon(game, entry.image, 750, bottom+29, 38, 38)
            game.text(777, bottom+37, entry.name, 15, CYAN if self.equipment == entry.image else MUTED)
            level = state.personal_equipment[entry.image]
            label = f'+{level}' if level is not None else '제작 중' if entry.image in state.personal_jobs else '미보유'
            game.text(777, bottom+15, label, 15, GOLD)
        draw_item_icon(game, self.equipment, 480, 450, 80, 80)
        game.text(372, 395, self.panel.entry.name, 18)
        level = state.personal_equipment[self.equipment]
        if level is not None:
            quantity_badge(game, 300, 315, f'+{level}', '현재', CYAN, 172)
            quantity_badge(game, 500, 315, f'+{min(MAX_ENHANCEMENT,level+1)}', '최대' if level>=MAX_ENHANCEMENT else '다음', GOLD, 172)
            if level < MAX_ENHANCEMENT:
                draw_item_icon(game, 'item_chip', 327, 280, 36, 36)
                game.text(358, 280, '강화 비용', 18, MUTED)
                game.text(472, 280, str(personal_upgrade_cost(level)), 26, GOLD)
                draw_item_icon(game,'coins',327,242,36,36)
                game.text(358,242,'코인',18,MUTED)
                game.text(472,242,str(enhancement_cost(self.equipment,level)),26,GOLD)
                game.text(300, 210, '정밀제어칩 보유', 18, MUTED)
                game.text(490, 210, str(state.rewards['item_chip']), 26, CYAN)
                game.text(300, 180, f'성능 {performance(self.equipment,level)}% → {performance(self.equipment,min(MAX_ENHANCEMENT,level+1))}%', 18, CYAN)
            else:
                game.text(320,270,'최대 강화 +5에 도달했습니다.',18,GOLD)
            available, reason = state.personal_upgrade_status(self.equipment)
            game.draw_button(ACTION, '개인 장비 강화' if level < MAX_ENHANCEMENT else '최대 강화 +5', available)
            return
        recipe = (*state.personal_recipe(self.equipment), 'item_core')
        for index, image in enumerate(recipe):
            left, bottom, right, top = ingredient_bounds(index)
            unit = self.selected_unit(index) if index < 3 else None
            loaded = unit is not None if index < 3 else self.core_loaded
            fill_rect(left, bottom, 200, 70, CYAN if loaded else (61, 79, 93))
            fill_rect(left+2, bottom+2, 196, 66, (24, 43, 55))
            game.text(left+10, top-13, ('초급 장비', '중급 장비', '에픽 장비', '고출력 코어')[index], 15, MUTED)
            draw_item_icon(game, image, left+25, bottom+27, 32, 32)
            name = NAMES[image] if index < 3 else '고출력 코어'
            game.text(left+47, bottom+32, name, 15)
            count = state.equipment[image] if index < 3 else state.rewards[image]
            if loaded:
                count -= 1 if index < 3 else PERSONAL_CORE_COST
            game.text(left+47, bottom+12, '보유', 15, MUTED)
            game.text(left+87, bottom+12, str(max(0,count)), 18, CYAN)
            if unit:
                game.text(right-38, top-13, f'+{unit.level}', 15, GOLD)
            elif index == 3:
                game.text(right-38, top-13, str(PERSONAL_CORE_COST), 18, GOLD)
        job = state.personal_jobs.get(self.equipment)
        remaining = max(0, job.ready_at-state.effective_time) if job else PERSONAL_CRAFT_SECONDS
        game.text(340, 202, '제작 시간', 18, MUTED)
        game.text(452, 202, f"{remaining:.1f}" if job else f"{remaining:g}", 26, GOLD)
        game.text(527, 202, '초', 18, MUTED)
        available, reason = self.status()
        label = '가방 공간 대기' if job and remaining == 0 else '제작 중' if job else '최상급 장비 제작'
        game.draw_button(ACTION, label, available and job is None)
