"""Minion dispatch selection and planetary gathering status."""

from math import ceil

import sdl2
import sdl2.sdlttf
from pico2d import pico2d as p2
from inventory_panel import BORDER, contains
from minion_view import draw_minion
from soundscape import play_cue
from minions import DISPATCH_LABELS, plan_dispatch
from gear_balance import RECOMMENDED
from ui import CYAN, GOLD, INK, MUTED, RED, draw_item_icon, fill_rect

DISPATCH_BUTTON = (660, 119, 890, 167)
DISPATCH_CLOSE = (860, 540, 970, 580)


def format_duration(seconds):
    seconds = max(0, ceil(seconds))
    return f'{seconds // 3600:02}:{seconds % 3600 // 60:02}:{seconds % 60:02}'


def gathering_count_weight(elapsed):
    elapsed = max(0, elapsed)
    phase = elapsed % 10
    if phase < 5:
        if elapsed < 10 or phase >= 0.45:
            return 0.0
        transition = phase/0.45
        return 1-transition*transition*(3-2*transition)
    transition = min(1, (phase-5)/0.45)
    return transition*transition*(3-2*transition)


def draw_fading_status(game, label, bounds, opacity):
    if opacity <= 0:
        return
    surface = sdl2.sdlttf.TTF_RenderUTF8_Blended(
        game.fonts[15].font, label.encode('utf-8'), sdl2.SDL_Color(248, 239, 218, 255))
    texture = sdl2.SDL_CreateTextureFromSurface(p2.renderer, surface)
    sdl2.SDL_FreeSurface(surface)
    sdl2.SDL_SetTextureBlendMode(texture, sdl2.SDL_BLENDMODE_BLEND)
    sdl2.SDL_SetTextureAlphaMod(texture, round(opacity*255))
    text_image = p2.Image(texture)
    left, bottom, right, top = bounds
    ratio = min(1, (right-left-12)/text_image.w)
    text_image.draw((left+right)/2, (bottom+top)/2,
                    text_image.w*ratio, text_image.h*ratio)


def draw_gathering_status(game, mission, bounds, now, missions=None):
    missions = [mission] if missions is None else missions
    total = sum(item.quantity*len(item.planet.resources) for item in missions)
    gathered = sum(sum(item.gathered_resources(now).values()) for item in missions)
    progress = sum(item.progress(now)*item.quantity*len(item.planet.resources)
                   for item in missions)/total
    left, bottom, right, top = bounds
    fill_rect(left, bottom, right-left, top-bottom, (125, 101, 58))
    fill_rect(left+2, bottom+2, right-left-4, top-bottom-4, (54, 36, 22))
    fill_rect(left+3, bottom+3, (right-left-6)*progress, top-bottom-6, (67, 122, 60))
    fill_rect(left+3, top-5, (right-left-6)*progress, 2, (118, 177, 91))
    phase = mission.phase(now)
    if phase == 'gathering':
        count_weight = gathering_count_weight(now-mission.gathering_at)
        draw_fading_status(game, '남은 시간 '+format_duration(mission.remaining(now)), bounds, 1-count_weight)
        draw_fading_status(game, f'채집량 {gathered}/{total}', bounds, count_weight)
    else:
        label = mission.return_label(now)+' '+format_duration(mission.remaining(now))
        draw_fading_status(game, label, bounds, 1)


def planet_missions(state, planet):
    return [(index, minion.dispatch) for index, minion in enumerate(state.minions)
            if minion.dispatch is not None and minion.dispatch.planet == planet]


def dispatch_send_bounds(index):
    bottom = 405 - index * 100
    return (785, bottom + 20, 950, bottom + 62)


def recall_bounds(slot):
    bottom = 409 - slot * 90
    return (1008, bottom + 7, 1138, bottom + 40)


def draw_dispatch_details(game, missions):
    now = game.state.effective_time
    game.text(750, 552, game.expedition.destination.name + ' · 미니언 파견', 22)
    for slot, (index, mission) in enumerate(missions):
        top = 485 - slot * 90
        bottom = top - 76
        fill_rect(750, bottom, 395, 80, (22, 39, 51))
        draw_minion(game, index, 783, bottom + 8, 0.9)
        game.text(824, top - 13, f'미니언 {index + 1}', 18, CYAN)
        phase = mission.phase(now)
        draw_gathering_status(game, mission, (824, bottom+10, 995, bottom+36), now)
        game.draw_button(recall_bounds(slot), '귀환', phase == 'gathering')
    game.text(750, 518, '채집 후 재료 보관대로 자동 귀환', 15, MUTED)


class DispatchPanel:
    def __init__(self, game, flight_panel):
        self.game = game
        self.flight_panel = flight_panel

    def handle_click(self, x, y):
        game = self.game
        if contains(DISPATCH_CLOSE, x, y):
            self.flight_panel.dispatch_open = False
            return
        for index in range(len(game.state.minions)):
            if contains(dispatch_send_bounds(index), x, y):
                success, message = game.state.start_minion_dispatch(index, self.flight_panel.dispatch_planet)
                game.feedback_success, game.feedback = success, message
                if success:
                    play_cue(game, "minion_dispatch")
                    self.flight_panel.dispatch_open = False
                    game.navigation_open = False
                    game.expedition.announce(message)
                return

    def draw(self):
        game = self.game
        planet = self.flight_panel.dispatch_planet
        fill_rect(105, 80, 1070, 554, INK, 200)
        fill_rect(280, 145, 720, 450, BORDER)
        fill_rect(281, 146, 718, 448, INK)
        game.text(310, 560, planet.name + '에 보낼 미니언', 26)
        game.text(310, 532, '장비가 부족하면 조기 귀환합니다. 미니언·장비는 보존됩니다.', 15, MUTED)
        tier,level=RECOMMENDED[planet.image]
        game.text(310,509,f'완주 기준 · 드릴·우주복·산소 각각 {tier}단계 +{level} 상당',15,GOLD)
        game.draw_button(DISPATCH_CLOSE, '닫기')
        for index, minion in enumerate(game.state.minions):
            bottom = 405 - index * 100
            fill_rect(310, bottom, 660, 90, (22, 39, 51))
            draw_minion(game, index, 371, bottom + 10, 1.1)
            game.text(430, bottom + 66, f'미니언 {index + 1}', 22)
            available = minion.owned and minion.dispatch is None
            if not minion.owned:
                status = '미구매'
            elif minion.dispatch is not None:
                status = minion.dispatch.planet.name + ' · 파견 중'
            else:
                plan = plan_dispatch(minion.equipped_items(game.state),planet)
                labels={'drill':'드릴','suit':'우주복','oxygen':'산소'}
                status = '부족: '+ '·'.join(labels[key] for key in plan.weak_categories) if plan.early else '완주 가능'
                if plan.early and not plan.weak_categories: status='산소 부족'
            game.text(430, bottom + 39, status, 15, GOLD if available and plan.early else CYAN if available else MUTED)
            if available:
                outcome='조기 귀환' if plan.early else '완주'
                game.text(430,bottom+14,f'예상 {plan.expected_quantity}개/종 · {outcome}',15,GOLD if plan.early else CYAN)
            for slot, item in enumerate(minion.equipped_items(game.state).values()):
                draw_item_icon(game, item.image, 640 + slot * 46, bottom + 45, 36, 36)
                game.text(628+slot*46,bottom+13,f'+{item.level}',15,GOLD)
            game.draw_button(dispatch_send_bounds(index), '파견 보내기', available)
        message = game.feedback or '부족한 장비는 예상 수확량을 줄입니다. 조기 귀환 시 희귀 완주 보상 없음.'
        game.text(310, 177, message, 15, CYAN if game.feedback_success else RED)
