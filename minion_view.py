"""Pixel companion silhouettes and workshop click targets."""

from inventory_panel import contains
from minions import MINION_POSITIONS
from ui import CYAN, GOLD, INK, MUTED, fill_rect

BODY_PARTS = ((-8, 52, 16, 4), (-12, 36, 24, 16), (-16, 38, 4, 10),
              (12, 38, 4, 10), (-10, 16, 20, 20), (-16, 16, 6, 18),
              (10, 16, 6, 18), (-10, 2, 8, 14), (2, 2, 8, 14))
COLORS = ((78, 205, 190), (241, 187, 83), (173, 137, 235))


def minion_bounds(index):
    x, y = MINION_POSITIONS[index]
    return (x - 42, y - 18, x + 42, y + 90)


def draw_minion(game, index, x, y, scale=1):
    minion = game.state.minions[index]
    if not minion.owned:
        pixels = {(px, py) for left, bottom, width, height in BODY_PARTS
                  for px in range(left, left + width, 2)
                  for py in range(bottom, bottom + height, 2)}
        for px, py in pixels:
            edge = any((px + dx, py + dy) not in pixels
                       for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)))
            if edge and (px // 2 + py // 2) % 4 < 2:
                fill_rect(x + px * scale, y + py * scale, 2 * scale, 2 * scale, CYAN, 190)
        return
    fill_rect(x - 20 * scale, y, 40 * scale, 4 * scale, INK, 110)
    color = COLORS[index]
    for left, bottom, width, height in BODY_PARTS:
        fill_rect(x + left * scale, y + bottom * scale, width * scale, height * scale, INK)
        fill_rect(x + (left + 2) * scale, y + (bottom + 2) * scale,
                  (width - 4) * scale, (height - 4) * scale, color)
    fill_rect(x - 9 * scale, y + 40 * scale, 18 * scale, 9 * scale, INK)
    for offset in (-5, 3):
        fill_rect(x + offset * scale, y + 43 * scale, 3 * scale, 3 * scale, CYAN)
    fill_rect(x - 5 * scale, y + 22 * scale, 10 * scale, 8 * scale, INK)
    fill_rect(x - 2 * scale, y + 24 * scale, 4 * scale, 4 * scale, CYAN)
    equipped = minion.equipped_items(game.state)
    suit = equipped.get('suit')
    if suit is not None:
        game.icons[suit.image].draw(x, y + 33 * scale, 52 * scale, 70 * scale)
        # The glowing eyes keep the companion identifiable inside the helmet.
        for offset in (-4, 2):
            fill_rect(x + offset * scale, y + 52 * scale, 2 * scale, 2 * scale, CYAN)
    oxygen = equipped.get('oxygen')
    if oxygen is not None:
        game.icons[oxygen.image].draw(x - 19 * scale, y + 25 * scale,
                                      22 * scale, 38 * scale)
    drill = equipped.get('drill')
    if drill is not None:
        fill_rect(x + 10 * scale, y + 24 * scale, 15 * scale, 5 * scale, color)
        game.icons[drill.image].draw(x + 29 * scale, y + 25 * scale,
                                    43 * scale, 34 * scale)
        fill_rect(x + 22 * scale, y + 21 * scale, 4 * scale, 5 * scale, color)


class MinionView:
    def __init__(self, game):
        self.game = game

    def handle_click(self, x, y):
        for index in range(len(MINION_POSITIONS)):
            if contains(minion_bounds(index), x, y):
                self.game.selected_minion = index
                self.game.feedback = ''
                self.game.player.moving = False
                self.game.player.walk_time = 0.0
                return True
        return False

    def draw(self):
        game = self.game
        for index, (x, y) in enumerate(MINION_POSITIONS):
            minion = game.state.minions[index]
            if contains(minion_bounds(index), *game.mouse):
                fill_rect(x - 40, y - 18, 80, 108, INK, 140)
            draw_minion(game, index, x, y, 1.15)
            game.text(x - 29, y + 81, f'미니언 {index + 1}', 15, MUTED)
            label = '장비 착용' if minion.owned else f'{minion.price:,}'
            game.text(x - 30, y - 9, label, 15, CYAN if minion.owned else GOLD)
