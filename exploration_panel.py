"""Flight console and the playable planetary surface UI."""

import ctypes
from math import atan2, cos, sin, tau

import sdl2
import sdl2.sdlttf
from pico2d import pico2d as p2

from dispatch_panel import (DISPATCH_BUTTON, DispatchPanel, draw_dispatch_details, draw_gathering_status,
                            planet_missions, recall_bounds)
from exploration import GAS_POSITIONS, GEAR_CATEGORIES, PLANETS, MINION_RARE_CHANCE_SCALE
from surface_assets import ORE_ROWS
from biomes import BIOMES
from enemy_vfx import draw_enemy_vfx
from inventory_panel import ITEM_NAMES
from ui import CONTROL_BAR, CREAM, CYAN, GOLD, INK, MUTED, RED, draw_item_icon, fill_rect


NAV_BUTTON = (1020, 578, 1240, 618)
NAV_CLOSE = (1020, 576, 1145, 620)
LAUNCH = (140, 119, 370, 167)
DISEMBARK = (400, 119, 630, 167)
OUTSIDE_BAG = (1040, 646, 1230, 686)


def contains(bounds, x, y):
    left, bottom, right, top = bounds
    return left <= x <= right and bottom <= y <= top


def planet_bounds(index):
    left = 140 + index % 3 * 178
    top = 520 - index // 3 * 100
    return (left, top - 88, left + 164, top)


def draw_drop_notice(game, y, label, resource, color):
    game.text(750, y, label, 15, color)
    width, height = ctypes.c_int(), ctypes.c_int()
    sdl2.sdlttf.TTF_SizeUTF8(game.fonts[15].font, label.encode('utf-8'),
                           ctypes.byref(width), ctypes.byref(height))
    icon_x = 750 + width.value + 18
    draw_item_icon(game, resource, icon_x, y, 24, 24)
    game.text(icon_x+18, y, '드랍', 15, color)


class FlightPanel:
    def __init__(self, game):
        self.game = game
        self.dispatch_panel = DispatchPanel(game, self)
        self.reset()

    def reset(self):
        self.dispatch_open = False
        self.dispatch_planet = None

    def handle_event(self, event):
        game = self.game
        if event.type == sdl2.SDL_MOUSEMOTION:
            game.mouse = event.x, 720 - event.y
        elif event.type == sdl2.SDL_KEYDOWN:
            if event.key in (sdl2.SDLK_ESCAPE, sdl2.SDLK_e, sdl2.SDLK_RETURN):
                if self.dispatch_open:
                    self.dispatch_open = False
                else:
                    game.navigation_open = False
        elif event.type == sdl2.SDL_MOUSEBUTTONDOWN and event.button == sdl2.SDL_BUTTON_LEFT:
            game.mouse = event.x, 720 - event.y
            self.handle_click(*game.mouse)

    def handle_click(self, x, y):
        game = self.game
        expedition = game.expedition
        tutorial = getattr(game, "tutorial", None)
        if self.dispatch_open:
            self.dispatch_panel.handle_click(x, y)
            return
        for slot, (index, mission) in enumerate(planet_missions(game.state, expedition.destination)):
            if contains(recall_bounds(slot), x, y):
                _, message = game.state.recall_minion(index)
                expedition.announce(message)
                return
        if contains(DISPATCH_BUTTON, x, y):
            if tutorial is not None:
                return
            self.dispatch_planet = expedition.destination
            self.dispatch_open = True
            game.feedback = ''
            game.feedback_success = True
            return
        if contains(NAV_CLOSE, x, y):
            game.navigation_open = False
        elif contains(LAUNCH, x, y):
            if tutorial is not None and not tutorial.allows_launch:
                return
            success, reason = expedition.launch()
            if success:
                game.navigation_open = False
            else:
                expedition.announce(reason)
        elif not expedition.flying:
            for index, planet in enumerate(PLANETS):
                if contains(planet_bounds(index), x, y):
                    if tutorial is None or tutorial.select_planet(planet):
                        expedition.destination = planet
                    return

    def draw(self):
        game = self.game
        expedition = game.expedition
        fill_rect(0, 44, 1280, 676, INK, 215)
        fill_rect(105, 80, 1070, 554, (61, 79, 93))
        fill_rect(106, 81, 1068, 552, INK)
        game.text(140, 597, '행성 항로 · 탐사 준비', 30)
        game.draw_button(NAV_CLOSE, '닫기')
        game.text(140, 552, '목적지', 22)
        for index, planet in enumerate(PLANETS):
            left, bottom, right, top = planet_bounds(index)
            selected = expedition.destination == planet
            missions = planet_missions(game.state, planet)
            if missions:
                fill_rect(left, bottom, right-left, top-bottom, GOLD if selected else (61, 79, 93))
                fill_rect(left+2, bottom+2, right-left-4, top-bottom-4, INK)
                game.text(left+12, top-19, planet.name, 22, GOLD if selected else CREAM)
                names = '·'.join(str(index+1) for index, _ in missions)
                game.text(left+12, top-42, '미니언 ' + names, 15, CYAN)
                mission = next((mission for _, mission in missions
                                if mission.phase(game.state.effective_time) == 'gathering'), missions[0][1])
                now = game.state.effective_time
                draw_gathering_status(game, mission, (left+9, bottom+7, right-9, bottom+33),
                                      now, [item for _, item in missions])
                continue
            fill_rect(left, bottom, right-left, top-bottom, GOLD if selected else (61, 79, 93))
            game.exploration_images[planet.image].draw((left+right)/2, (top+bottom)/2, right-left-4, top-bottom-4)
            fill_rect(left+2, bottom+2, right-left-4, top-bottom-4, INK, 175)
            game.text(left+12, top-21, planet.name, 22, GOLD if selected else CREAM)
            game.text(right-54, top-22, f'{planet.flight_seconds}초', 15, MUTED)
            for offset, resource in enumerate(planet.resources + ((planet.rare_resource,) if planet.rare_resource else ())):
                draw_item_icon(game, resource, left+28+offset*44, bottom+26, 34, 34)
            if planet.rare_resource:
                game.text(left+101, bottom+49, f'{planet.rare_chance:.0%}', 15, GOLD)
        missions = planet_missions(game.state, expedition.destination)
        if missions:
            draw_dispatch_details(game, missions)
        else:
            game.text(750, 552, expedition.destination.name + ' · 탐사 정보', 22)
            frame = PLANETS.index(expedition.destination)
            game.airlock.planets.draw_frame(frame, 940, 380,
                300/game.airlock.planets.frames[frame]['frame']['w'])
        allowed, reason = expedition.launch_status()
        tutorial = getattr(game, "tutorial", None)
        allowed = allowed and (tutorial is None or tutorial.allows_launch)
        game.draw_button(LAUNCH, '비행 시작', allowed)
        game.draw_button(DISPATCH_BUTTON, '미니언 파견', tutorial is None and not game.state.session_over)
        if expedition.destination.rare_resource:
            planet = expedition.destination
            draw_drop_notice(game, 204, f'채굴완료시 {planet.rare_chance:.0%} 확률로',
                             planet.rare_resource, GOLD)
            chance = planet.rare_chance * MINION_RARE_CHANCE_SCALE
            draw_drop_notice(game, 179, f'미니언 파견시 {chance:.2%}',
                             planet.rare_resource, MUTED)
        if expedition.flying:
            game.text(140, 207, f'{expedition.flight_destination.name} 이동 중', 22, CYAN)
            game.text(410, 207, f'{expedition.flight_remaining:.1f}초', 26, GOLD)
        elif expedition.planet:
            game.text(140, 207, f'현재 위치 · {expedition.planet.name}', 22, CYAN)
        else:
            game.text(140, 207, reason or '목적지를 선택하고 비행을 시작하세요.', 15, MUTED)
        if expedition.notice:
            game.text(140, 96, expedition.notice, 15, GOLD)
        if self.dispatch_open:
            self.dispatch_panel.draw()


class SurfaceView:
    def __init__(self, game):
        self.game = game

    def handle_event(self, event):
        game = self.game
        expedition = game.expedition
        if event.type == sdl2.SDL_MOUSEMOTION:
            game.mouse = event.x, 720-event.y
        elif event.type == sdl2.SDL_KEYDOWN:
            if event.key == sdl2.SDLK_r:
                game.toggle_inventory()
            elif event.key == sdl2.SDLK_ESCAPE:
                if game.inventory_open:
                    game.toggle_inventory()
                else:
                    expedition.announce('착륙선 입구로 돌아와 E키로 탑승하세요.')
            elif event.key in (sdl2.SDLK_e, sdl2.SDLK_RETURN) and not game.inventory_open:
                game.airlock.begin_return()
            elif event.key == sdl2.SDLK_SPACE and not game.inventory_open:
                expedition.attack(game.player)
            elif event.key == sdl2.SDLK_F10:
                game.state.apply_cheat()
        elif event.type == sdl2.SDL_MOUSEBUTTONDOWN and event.button == sdl2.SDL_BUTTON_LEFT:
            game.mouse = event.x, 720-event.y
            if game.inventory_open:
                game.inventory_panel.handle_click(*game.mouse)
            elif contains(OUTSIDE_BAG, *game.mouse):
                game.toggle_inventory()
            else:
                expedition.attack(game.player)

    def draw_prop(self, kind, item):
        game = self.game
        expedition = game.expedition
        if kind == 'ship':
            game.exploration_images['ship'].draw(160, 415, 250, 250)
        elif kind == 'node':
            frame = ORE_ROWS[item.resource] * 3 + item.sprite_stage
            shake = sin(expedition.surface_time * 55) * 1.4 if expedition.mining_node is item else 0
            sprites = game.cracked_ores if item.unstable else game.ore_sprites
            sprites.draw_frame(frame, item.x + shake, item.y - 12, 0.42)
            mode = BIOMES[expedition.planet.image].mode
            if mode == 'weak':
                game.text(item.x+item.weak_side*54-6,item.y+35,'◀' if item.weak_side<0 else '▶',18,CYAN)
            elif mode=='ice' and item.shell>0:
                game.surface_effects['ice-crystal'].draw(expedition.surface_time%1.8,item.x,item.y,.7,loop=True)
            elif mode in ('electric','shield'):
                blocked=(expedition.surface_time%5<1.5) if mode=='electric' else (expedition.surface_time%6<2.5)
                if blocked: game.surface_effects['charge-up'].draw(.3+expedition.surface_time%1.2,item.x,item.y,.8,loop=True)
            if item.heat>0 and mode in ('heat','solar','acid'):
                fill_rect(item.x-26,item.y-28,52*min(1,item.heat/3),4,RED)
            draw_item_icon(game, item.resource, item.x + 38, item.y + 83, 27, 27)
            fill_rect(item.x - 22, item.y + 77, 43, 23, INK, 220)
            game.text(item.x - 16, item.y + 89, f'{item.remaining}/5', 15, CYAN)
            if item.unstable:
                length = 12 + item.strain * 4
                sdl2.SDL_SetRenderDrawColor(p2.renderer, *(RED if item.explosion_at else GOLD), 255)
                for direction in (-2.3, -0.5, 1.3):
                    sdl2.SDL_RenderDrawLine(p2.renderer, int(item.x), int(720-item.y-25),
                                          int(item.x+cos(direction)*length),
                                          int(720-item.y-25-sin(direction)*length))
                if item.explosion_at:
                    warning = RED if int(expedition.surface_time * 8) % 2 else GOLD
                    lift = 3 * abs(sin(expedition.surface_time * 10))
                    fill_rect(item.x-15, item.y+104+lift, 30, 39, warning)
                    fill_rect(item.x-12, item.y+107+lift, 24, 33, INK)
                    game.text(item.x-6, item.y+124+lift, '!', 30, warning)
        elif kind == 'alien':
            profile = BIOMES[item.species]
            sprites = game.monster_sprites[profile.atlas]
            frame = profile.offset+item.animation_frame(expedition.surface_time)
            bob = sin(expedition.surface_time*4)*4 if profile.attack in ('lightning','spin','homing','nova') else 0
            sprites.draw_frame(frame,item.x,item.y+bob,100/sprites.frames[frame]['frame']['w'],flip=not item.facing_left)
            bar_y = item.y+(104 if item.species=='sun' else 84)
            fill_rect(item.x-23,bar_y,46,4,INK)
            fill_rect(item.x-23,bar_y,46*max(0,item.health)/item.max_health,4,RED)
        else:
            game.draw_shadow()
            if game.airlock.boarding:
                game.airlock.draw_player(game.explorer_sheet)
            elif expedition.attacking:
                self.draw_attacking_player()
            elif expedition.mining_node is not None:
                self.draw_mining_player()
            else:
                game.player.draw(game.explorer_sheet)

    def draw_attacking_player(self):
        game = self.game
        expedition = game.expedition
        player = game.player
        progress = max(0, min(1, (expedition.surface_time-expedition.attack_started_at)/0.4))
        if progress < 0.25:
            swing = -0.6 - progress * 2
        elif progress < 0.65:
            strike = (progress-0.25)/0.4
            swing = -1.1 + 2.2 * (1-(1-strike)**3)
        else:
            swing = 1.1 * (1-(progress-0.65)/0.35)
        angle = expedition.attack_angle
        facing = ('right' if cos(angle) >= 0 else 'left') if abs(cos(angle)) >= abs(sin(angle)) else ('up' if sin(angle) > 0 else 'down')
        row = player.ANIMATION_ROWS[facing]
        frame = 0 if progress < 0.25 or progress > 0.85 else 2
        lunge = sin(progress * tau/2) * 6
        game.explorer_sheet.clip_composite_draw(
            frame*64, game.explorer_sheet.h-(row+1)*96, 64, 96,
            -swing*0.07, '', player.x+cos(angle)*lunge,
            player.y+41+sin(angle)*lunge, 64, 96)
        drill_angle = angle+swing
        x = player.x+cos(drill_angle)*32
        y = player.y+32+sin(drill_angle)*24
        drill = expedition.active_loadout['drill'].image
        game.icons[drill].composite_draw(drill_angle+tau/2, '', x, y, 66, 50)
        fill_rect(x-cos(drill_angle)*3-3, y-sin(drill_angle)*3-3,
                  6, 6, (189, 195, 188))

    def draw_mining_player(self):
        game = self.game
        expedition = game.expedition
        player = game.player
        node = expedition.mining_node
        angle = atan2(node.y + 16 - (player.y + 32), node.x - player.x)
        if abs(cos(angle)) > abs(sin(angle)):
            facing = 'right' if cos(angle) > 0 else 'left'
        else:
            facing = 'up' if sin(angle) > 0 else 'down'
        row = player.ANIMATION_ROWS[facing]
        frame = player.WALK_FRAMES[int(expedition.surface_time * 12) % 4]
        vibration = sin(expedition.surface_time * 65)
        bob = sin(expedition.surface_time * 24) * 1.4
        game.explorer_sheet.clip_composite_draw(
            frame * 64, game.explorer_sheet.h - (row + 1) * 96, 64, 96,
            cos(angle) * 0.035, '', player.x + cos(angle) * 2,
            player.y + 41 + bob, 64, 96)
        drill = expedition.active_loadout['drill'].image
        x = player.x + cos(angle) * (29 + vibration)
        y = player.y + 32 + sin(angle) * 20 + bob
        game.icons[drill].composite_draw(angle + tau / 2, '', x, y, 58, 46)
        game.surface_effects['hit-spark'].draw(expedition.surface_time % 0.5,
                                               x + cos(angle) * 25,
                                               y + sin(angle) * 25, 0.48)

    def draw_gas(self, foreground=False):
        expedition = self.game.expedition
        for index, (x, y) in enumerate(GAS_POSITIONS):
            age = expedition.gas_effect_time(index)
            if age is None:
                continue
            if not foreground:
                self.game.surface_effects['geyser'].draw(age, x, y, 0.95)
            elif expedition.gas_phase(index) == 'active':
                self.game.surface_effects['poison-cloud'].draw(age - 1.15, x, y, 0.62)

    def draw(self):
        game = self.game
        expedition = game.expedition
        game.exploration_images[expedition.planet.image].draw(640, 360, 1280, 720)
        self.draw_gas()
        props = [(350, 'ship', None), (game.player.y, 'player', None)]
        props += [(node.y, 'node', node) for node in expedition.nodes if node.remaining > 0]
        props += [(alien.y, 'alien', alien) for alien in expedition.aliens if alien.health > 0]
        for _, kind, item in sorted(props, key=lambda row: row[0], reverse=True):
            self.draw_prop(kind, item)
        self.draw_gas(foreground=True)
        draw_enemy_vfx(game)
        for effect in expedition.effects:
            scale = {'dirt-explosion': 0.7, 'small-explosion': 1.25}.get(effect.name, 0.85)
            game.surface_effects[effect.name].draw(expedition.surface_time - effect.started_at,
                                                   effect.x, effect.y, scale, effect.flip)
        node = expedition.nearest_node(game.player)
        if node:
            fill_rect(node.x-50, node.y-33, 100, 6, INK)
            progress = 1-node.shell/1.5 if node.shell>0 else node.progress/expedition.mining_seconds
            fill_rect(node.x-50, node.y-33, 100*min(1,progress), 6, CYAN)
            if not expedition.near_ship(game.player):
                mode = BIOMES[expedition.planet.image].mode
                hint = 'E 길게 채집'
                if mode=='pressure' and node.progress>=expedition.mining_seconds: hint='E 놓아 획득'
                elif mode in ('heat','solar') and node.heat>=(3 if mode=='heat' else 2.2): hint='과열 · E 놓아 냉각'
                elif mode=='ice' and node.shell>0: hint='얼음 껍질 파괴 중'
                elif mode=='electric' and expedition.surface_time%5<1.5: hint='방전 중 · 대기'
                elif mode=='shield' and expedition.surface_time%6<2.5: hint='보호막 닫힘 · 대기'
                game.text(node.x-55, node.y-49, hint, 15, GOLD)
        if game.airlock.boarding:
            game.text(115, 282, '우주선 탑승 중', 18, CYAN)
        else:
            game.text(115, 282, 'E  우주선 귀환', 18, CYAN if expedition.near_ship(game.player) else MUTED)
        self.draw_meters()
        game.text(555, 681, expedition.planet.name+' 탐사', 26)
        fill_rect(460,632,570,26,INK,220)
        game.text(470, 645, BIOMES[expedition.planet.image].hint, 15, GOLD)
        game.draw_button(OUTSIDE_BAG, '인벤토리 · R')
        self.draw_minimap()
        fill_rect(0, -1, 1281, 66, CONTROL_BAR)
        controls = ('R / ESC  인벤토리 닫기' if game.inventory_open
                    else 'WASD 이동   E 길게 채집   SPACE / 좌클릭 전투   R 인벤토리')
        game.text(24, 24, controls, 15, CREAM)
        for index, image in enumerate(expedition.planet.resources + ((expedition.planet.rare_resource,) if expedition.planet.rare_resource else ())):
            x = 650+index*125
            draw_item_icon(game, image, x, 32, 42, 42)
            game.text(x+29, 32, str(game.state.resource_inventory(image)[image]), 26, CYAN)
        if expedition.oxygen <= expedition.max_oxygen*0.2:
            fill_rect(465, 578, 495, 36, INK, 225)
            game.text(483, 596, '산소 부족 · 우주선으로 귀환하세요!', 22, RED)
        if game.inventory_open:
            game.inventory_panel.draw()
        self.draw_notice()

    def draw_meters(self):
        game = self.game
        expedition = game.expedition
        meters = (
            ('health', '체력', 674, expedition.health, 100, RED, (91, 27, 208, 22)),
            ('oxygen', '산소', 588, expedition.oxygen, expedition.max_oxygen,
             RED if expedition.oxygen <= expedition.max_oxygen*0.2 else CYAN, (105, 26, 194, 22)),
        )
        for kind, label, y, value, maximum, color, well in meters:
            game.mining_meters[kind].draw(178, y, 320, 78)
            left, bottom, width, height = well
            ratio = max(0, min(1, value/maximum))
            fill_rect(18+left, y-39+bottom, width*ratio, height, color)
            highlight = tuple(min(255, component+35) for component in color)
            fill_rect(18+left, y-39+bottom+height-3, width*ratio, 3, highlight)
            fill_rect(339, y-27, 108, 55, INK, 220)
            game.text(348, y+14, label, 15, MUTED)
            game.text(348, y-10, f'{int(value)}/{int(maximum)}', 22, color)

    def draw_minimap(self):
        game = self.game
        expedition = game.expedition
        fill_rect(1050, 506, 182, 125, INK, 225)
        for x,y,color in [(160,350,GOLD), (game.player.x,game.player.y,CYAN)]+[
                (node.x,node.y,(200,200,220)) for node in expedition.nodes if node.remaining>0]:
            fill_rect(1058+x/1280*164, 514+y/720*108, 5, 5, color)

    def draw_notice(self):
        game = self.game
        expedition = game.expedition
        if not expedition.outside and (expedition.flying or (
                expedition.planet and expedition.notice.startswith(expedition.planet.name+'에 도착'))):
            return
        if expedition.flying:
            message = f'{expedition.flight_destination.name} 이동 중 · {expedition.flight_remaining:.1f}초'
        elif expedition.state.clock() < expedition.notice_until:
            message = expedition.notice
        else:
            return
        y = 76 if expedition.outside else 628
        fill_rect(300,y,710,33,INK,230)
        game.text(315,y+16,message,18,GOLD)
