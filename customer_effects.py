"""Customer buff notifications and the automatically opened reward chest."""

from math import ceil
from pico2d import pico2d as p2

from surface_assets import SpriteAtlas
from ui import CYAN, GOLD, INK, MUTED, fill_rect


class CustomerEffectsView:
    def __init__(self, game, assets):
        self.game = game
        self.banner = p2.load_image(str(assets / 'ui_customer_effect_banner.png'))
        self.chest = SpriteAtlas(assets / 'ui_suspicious_chest_open')

    def draw(self):
        game = self.game
        state = game.state
        if state.result is not None:
            return
        now = state.clock()
        notices = [(kind, started) for kind, started in state.customer_effect_notices.items()
                   if 0 <= now-started < 10]
        for index, (kind, started) in enumerate(notices):
            y = 677-index*80
            self.banner.draw(740, y, 570, 72)
            sale = kind == 'sale_boost'
            icon = 'coins' if sale else 'item_secret'
            game.icons[icon].draw(526, y+2, 36, 36)
            title = '판매 가격 1.2배 상승' if sale else '대여 성공 확률 100%'
            remaining = ceil(state.customer_effect_remaining(kind))
            game.text(565, y+12, title, 18, GOLD if sale else CYAN)
            game.text(568, y-12, f'60초 효과 적용 · 남은 {remaining}초', 15, MUTED)
        opened = state.customer_effect_notices.get('rental_guarantee')
        if opened is not None and 0 <= now-opened < 2.2:
            age = now-opened
            self.chest.draw_frame(min(3, int(age*5)), 640, 390, 1.8)
            fill_rect(437, 248, 406, 34, INK, 225)
            game.text(452, 265, '상자 자동 사용 · 대여 성공률 100%', 15, CYAN)
