"""Workshop window travel and the door-based disembark sequence."""
import ctypes
from collections import deque
from math import hypot

import sdl2
from pico2d import pico2d as p2

from exploration import PLANETS
from inventory_panel import ITEM_NAMES
from surface_assets import SpriteAtlas
from ui import CREAM, CYAN, GOLD, INK, MUTED, draw_item_icon, fill_rect
from workshop import WALKABLE_ROOM, OBSTACLES

DOOR_BOUNDS = (560, 350, 720, 530)
DOOR_FEET = (640, 378)
EXIT_BUTTON = (410, 145, 620, 191)
CANCEL_EXIT = (650, 145, 870, 191)


def contains(bounds, x, y):
    return bounds[0] <= x <= bounds[2] and bounds[1] <= y <= bounds[3]


def window_body(expedition):
    """The departure body recedes before the arrival body approaches."""
    if not expedition.flying:
        return expedition.planet or PLANETS[2], 480.0
    progress = max(0, min(1, 1-expedition.flight_remaining/expedition.flight_destination.flight_seconds))
    if progress < 0.5:
        planet, amount = expedition.flight_origin, 1-progress*2
    else:
        planet, amount = expedition.flight_destination, (progress-0.5)*2
    smooth = amount*amount*(3-2*amount)
    return planet, 480*smooth


def door_path(player):
    points = {(x, y) for x in range(80, 1201, 20) for y in range(80, 381, 20)
              if player.can_stand(x, y, WALKABLE_ROOM, OBSTACLES)}
    start = min(points, key=lambda point: hypot(point[0]-player.x, point[1]-player.y))
    goal = (640, 380)
    queue, previous = deque([start]), {start: None}
    while queue:
        point = queue.popleft()
        if point == goal:
            route = []
            while point is not None:
                route.append(point)
                point = previous[point]
            return list(reversed(route)) + [DOOR_FEET]
        for dx, dy in ((20, 0), (-20, 0), (0, 20), (0, -20)):
            neighbor = (point[0]+dx, point[1]+dy)
            if neighbor in points and neighbor not in previous and all(
                    player.can_stand(point[0]+dx*t/4, point[1]+dy*t/4, WALKABLE_ROOM, OBSTACLES)
                    for t in range(1, 5)):
                previous[neighbor] = point
                queue.append(neighbor)
    return None


def draw_equipment(game):
    fill_rect(410, 230, 460, 342, (61, 79, 93))
    fill_rect(412, 232, 456, 338, (16, 30, 44))
    game.text(426, 548, '착용 중인 탐사 장비', 22)
    game.text(426, 518, '장비 변경은 캐릭터 인벤토리에서', 15, MUTED)
    items = game.expedition.equipped_items()
    for index, (category, label) in enumerate(zip(('drill', 'suit', 'oxygen'), ('드릴', '우주복', '산소 장치'))):
        top = 486-index*92
        fill_rect(426, top-64, 64, 64, (61, 79, 93))
        fill_rect(428, top-62, 60, 60, INK)
        game.text(510, top-14, label, 18, MUTED)
        item = items.get(category)
        if item:
            draw_item_icon(game, item.image, 458, top-32, 60, 60, framed=False)
            game.text(510, top-44, ITEM_NAMES[item.image], 15, CYAN)
            game.text(810, top-44, f'+{item.level}', 15, GOLD)
        else:
            game.text(510, top-44, '미착용', 18, MUTED)


class Airlock:
    def __init__(self, game, assets):
        self.game = game
        self.door = SpriteAtlas(assets/'workshop_airlock')
        self.planets = SpriteAtlas(assets/'window_planets')
        self.reset()

    def reset(self):
        self.dialogue = False
        self.phase = None
        self.age = 0.0
        self.path = []

    @property
    def busy(self):
        return self.phase is not None

    def open(self):
        if self.busy or self.game.expedition.outside:
            return
        self.dialogue = True
        self.game.player.moving = False

    def confirm(self):
        allowed, reason = self.game.expedition.disembark_status()
        if not allowed:
            self.game.expedition.announce(reason)
            return False
        path = door_path(self.game.player)
        if path is None:
            self.game.expedition.announce('문으로 이동할 수 없습니다.')
            return False
        self.path = path
        self.dialogue = False
        self.phase, self.age = 'walking', 0.0
        return True

    def handle_event(self, event):
        if self.busy:
            return
        if event.type == sdl2.SDL_KEYDOWN:
            if event.key in (sdl2.SDLK_ESCAPE, sdl2.SDLK_e):
                self.dialogue = False
            elif event.key in (sdl2.SDLK_RETURN, sdl2.SDLK_SPACE):
                self.confirm()
        elif event.type == sdl2.SDL_MOUSEMOTION:
            self.game.mouse = event.x, 720-event.y
        elif event.type == sdl2.SDL_MOUSEBUTTONDOWN and event.button == sdl2.SDL_BUTTON_LEFT:
            x, y = event.x, 720-event.y
            if contains(EXIT_BUTTON, x, y):
                self.confirm()
            elif contains(CANCEL_EXIT, x, y):
                self.dialogue = False

    def update(self, dt):
        if not self.busy:
            return
        if self.game.state.session_over:
            self.game.player.moving = False
            self.reset()
            return
        player = self.game.player
        if self.phase == 'walking':
            while self.path and dt > 0:
                target = self.path[0]
                dx, dy = target[0]-player.x, target[1]-player.y
                distance = hypot(dx, dy)
                if distance < .1:
                    self.path.pop(0)
                    continue
                step = min(dt, distance/player.SPEED)
                before = (player.x, player.y)
                player.update(dx, dy, step, WALKABLE_ROOM, OBSTACLES)
                if hypot(player.x-before[0], player.y-before[1]) < .001:
                    self.reset()
                    self.game.expedition.announce('문까지의 이동 경로가 막혔습니다.')
                    return
                dt -= step
            if not self.path:
                player.moving = False
                player.facing = 'up'
                self.phase, self.age = 'opening', 0.0
        else:
            self.age += dt
            if self.phase == 'opening' and self.age >= .65:
                self.phase, self.age = 'entering', 0.0
            elif self.phase == 'entering':
                player.y = DOOR_FEET[1]+min(1, self.age/.7)*30
                player.moving = True
                player.walk_time += dt
                if self.age >= .7:
                    allowed, reason = self.game.expedition.leave_ship(player)
                    if not allowed:
                        player.x, player.y = DOOR_FEET
                        self.game.expedition.announce(reason)
                    player.moving = False
                    self.reset()

    def draw_player(self):
        player = self.game.player
        opacity = max(0, 1-self.age/.7) if self.phase == 'entering' else 1
        sdl2.SDL_SetTextureAlphaMod(self.game.player_sheet.texture, round(opacity*255))
        try:
            player.draw(self.game.player_sheet)
        finally:
            sdl2.SDL_SetTextureAlphaMod(self.game.player_sheet.texture, 255)

    def draw_world(self):
        frame = min(3, int(self.age/.18)) if self.phase == 'opening' else 3 if self.phase == 'entering' else 0
        self.door.draw_frame(frame, 640, 440, 180/self.door.frames[0]['frame']['h'])
        expedition = self.game.expedition
        if expedition.flying:
            label = f'{expedition.flight_destination.name}으로 이동 중 · {expedition.flight_remaining:.1f}초'
        elif expedition.planet:
            label = f'{expedition.planet.name}에 도착했습니다'
        else:
            label = '목적지로 비행 후 출입문을 이용하세요'
        fill_rect(482, 540, 316, 30, INK, 220)
        self.game.text(496, 555, label, 18 if expedition.planet else 15, CYAN if expedition.planet else GOLD)
        if not self.busy:
            self.game.text(590, 530, '출입문 · 클릭', 15, MUTED)

    def draw_window(self):
        expedition = self.game.expedition
        planet, size = window_body(expedition)
        px, py = 1026, 629
        index = PLANETS.index(planet)
        previous = sdl2.SDL_Rect()
        had_clip = sdl2.SDL_RenderIsClipEnabled(p2.renderer)
        sdl2.SDL_RenderGetClipRect(p2.renderer, ctypes.byref(previous))
        try:
            for screen_y in range(38, 144):
                inset = max(0, 62-screen_y, screen_y-119)
                left, right = 914+inset, 1138-inset
                clip = sdl2.SDL_Rect(left, screen_y, right-left, 1)
                sdl2.SDL_RenderSetClipRect(p2.renderer, ctypes.byref(clip))
                fill_rect(left, 720-screen_y-1, right-left, 1, (4, 14, 36))
                if size >= 1:
                    self.planets.draw_frame(index, px, py, size/self.planets.frames[index]['frame']['w'])
        finally:
            sdl2.SDL_RenderSetClipRect(p2.renderer, ctypes.byref(previous) if had_clip else None)
        for x, y in ((956, 659), (975, 629), (1098, 670), (929, 619), (1000, 650)):
            if hypot(x-px,y-py) > size*.44:
                fill_rect(x, y, 2, 2, (156, 207, 239))

    def draw_dialogue(self):
        if not self.dialogue:
            return
        game = self.game
        fill_rect(0, 44, 1280, 676, INK, 185)
        fill_rect(380, 100, 520, 526, (61, 79, 93))
        fill_rect(382, 102, 516, 522, INK)
        game.text(410, 597, '우주선 밖으로 나갈까요?', 26)
        draw_equipment(game)
        allowed, reason = game.expedition.disembark_status()
        game.text(410, 214, reason or f'{game.expedition.planet.name} 탐사를 시작합니다.', 15, GOLD)
        game.draw_button(EXIT_BUTTON, '나가기', allowed)
        game.draw_button(CANCEL_EXIT, '취소')
