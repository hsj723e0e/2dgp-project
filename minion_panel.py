"""Companion purchase and equipment management panel."""

from soundscape import play_cue
from inventory_panel import (BAG_ORIGIN, BORDER, CLOSE_BAG, EQUIPMENT_ORIGIN, GEAR_LABELS,
                             ITEM_NAMES, SLOT_SIZE, SURFACE, contains, draw_grid, slot_bounds)
from minions import GEAR_CATEGORIES, DISPATCH_LABELS
from minion_view import draw_minion
from ui import CYAN, GOLD, INK, MUTED, RED, draw_item_icon, fill_rect

BUY_BUTTON = (570, 257, 930, 305)


class MinionPanel:
    def __init__(self, game):
        self.game = game

    def handle_click(self, x, y):
        game = self.game
        index = game.selected_minion
        if contains(CLOSE_BAG, x, y):
            game.close_panel()
            return
        minion = game.state.minions[index]
        if not minion.owned:
            if contains(BUY_BUTTON, x, y):
                game.feedback_success, game.feedback = game.state.buy_minion(index)
                if game.feedback_success:
                    play_cue(game, "minion_hello")
            return
        for slot, category in enumerate(GEAR_CATEGORIES):
            if contains(slot_bounds(EQUIPMENT_ORIGIN, slot, 1), x, y):
                game.feedback_success, game.feedback = game.state.unequip_minion(index, category)
                return
        for slot, item in enumerate(game.state.inventory_items()):
            if contains(slot_bounds(BAG_ORIGIN, slot, 3), x, y):
                game.feedback_success, game.feedback = game.state.equip_minion(index, item)
                if game.feedback_success:
                    token = (item.image, item.unit_id)
                    game.expedition.loadout = {category: equipped
                                               for category, equipped in game.expedition.loadout.items()
                                               if equipped != token}
                return

    def draw(self):
        game = self.game
        index = game.selected_minion
        minion = game.state.minions[index]
        fill_rect(0, 44, 1280, 676, INK, 190)
        fill_rect(270, 131, 740, 451, BORDER)
        fill_rect(271, 132, 738, 449, INK)
        game.text(308, 540, f'미니언 {index + 1}', 26)
        if not minion.owned:
            draw_minion(game, index, 427, 329, 2.3)
            game.text(570, 454, '미니언 구매', 26)
            game.text(570, 408, '구매 후 클릭해서 장비를 착용시키세요.', 15, MUTED)
            game.text(570, 370, f'보유 코인  {game.state.coins:,}', 18, GOLD)
            game.draw_button(BUY_BUTTON, f'{minion.price:,} 코인으로 구매',
                             game.state.coins >= minion.price)
        else:
            bag = game.state.inventory_items()
            equipped = minion.equipped_items(game.state)
            game.text(324, 509, '가방', 22)
            game.text(448, 509, f'{len(bag)} / 9', 22, GOLD)
            draw_grid(game, BAG_ORIGIN, bag, 3, 3,
                      selected_item_tokens={(item.image, item.unit_id) for item in equipped.values()})
            game.text(656, 509, '착용 장비', 22)
            for slot, (category, label) in enumerate(zip(GEAR_CATEGORIES, GEAR_LABELS)):
                left, bottom, right, top = slot_bounds(EQUIPMENT_ORIGIN, slot, 1)
                fill_rect(left, bottom, SLOT_SIZE, SLOT_SIZE, BORDER)
                fill_rect(left + 2, bottom + 2, SLOT_SIZE - 4, SLOT_SIZE - 4, SURFACE)
                game.text(right + 16, top - 13, label, 18, MUTED)
                item = equipped.get(category)
                if item:
                    draw_item_icon(game, item.image, left + 30, bottom + 30, 56, 56, framed=False)
                    game.text(right + 16, bottom + 17, ITEM_NAMES[item.image], 15, CYAN)
                    game.text(left + 22, bottom + 10, f'+{item.level}', 15, GOLD)
                else:
                    game.text(right + 16, bottom + 17, '미착용', 15, MUTED)
            draw_minion(game, index, 575, 339, 1.5)
            if minion.dispatch is not None:
                mission = minion.dispatch
                phase = mission.phase(game.state.effective_time)
                game.text(308, 258, mission.planet.name+' · '+mission.return_label(game.state.effective_time), 18, GOLD)
                game.text(308, 230, '공방으로 복귀하면 장비를 변경할 수 있습니다.', 15, MUTED)
            else:
                last=minion.last_dispatch
                if last is not None:
                    amount=sum(last.loot().values())
                    result=last.outcome_reason
                    game.text(308,258,f'최근 파견 · {result} · 회수 {amount}개',15,GOLD)
                game.text(308, 230, '가방 장비 클릭 · 착용 / 착용 칸 클릭 · 해제', 15, MUTED)
        stale_departure = (minion.dispatch is None and minion.last_dispatch is not None
                           and game.feedback.startswith(f'미니언 {index+1} ·') and '파견 출발' in game.feedback)
        if game.feedback and not stale_departure:
            game.text(308, 205, game.feedback, 15, CYAN if game.feedback_success else RED)
        game.draw_button(CLOSE_BAG, '닫기')
