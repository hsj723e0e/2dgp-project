"""Workshop window travel and the door-based disembark sequence."""
from collections import deque
from math import hypot

import sdl2
from pico2d import pico2d as p2

from exploration import LANDING_POINT, PLANETS, SHIP_OBSTACLE
from inventory_panel import ITEM_NAMES
from surface_assets import SpriteAtlas
from ui import CREAM, CYAN, GOLD, INK, MUTED, draw_item_icon, fill_rect
from workshop import WALKABLE_ROOM, OBSTACLES

DOOR_BOUNDS = (560, 350, 720, 530)
DOOR_FEET = (640, 378)
RAMP_FOOT = (234, 319)
LANDER_HATCH = (216, 382)
BOARDING_SECONDS = 0.65
CABIN_ENTRY_SECONDS = 0.55
DOOR_CLOSE_SECONDS = 0.45
RETURN_WALK_SPEED = 185
EXIT_BUTTON = (410, 145, 620, 191)
CANCEL_EXIT = (650, 145, 870, 191)

# Outline of the exposed glass in the original workshop art, in screen coordinates.
WINDOW_CENTER = (1026, 91)
WINDOW_GLASS = (
    (911, 65), (940, 37), (977, 37), (984, 44), (1061, 44), (1068, 37),
    (1108, 37), (1134, 63), (1134, 116), (1127, 121), (1115, 126),
    (1109, 136), (1102, 143), (1064, 143), (1057, 136), (989, 136),
    (981, 144), (937, 144), (911, 121),
)
WINDOW_TRIANGLES = tuple(
    (WINDOW_CENTER, point, WINDOW_GLASS[(i + 1) % len(WINDOW_GLASS)])
    for i, point in enumerate(WINDOW_GLASS)
)


def contains(bounds, x, y):
    return bounds[0] <= x <= bounds[2] and bounds[1] <= y <= bounds[3]


def window_body(expedition):
    """The departure body recedes before the arrival body approaches."""
    if not expedition.flying:
        return expedition.planet, 480.0 if expedition.planet else 0.0
    progress = max(0, min(1, 1-expedition.flight_remaining/expedition.flight_destination.flight_seconds))
    if progress < 0.5:
        planet, amount = expedition.flight_origin, 1-progress*2
    else:
        planet, amount = expedition.flight_destination, (progress-0.5)*2
    smooth = amount*amount*(3-2*amount)
    return planet, 480*smooth if planet is not None else 0.0


def clip_polygon_to_rect(points, left, top, right, bottom):
    for axis, edge, sign in ((0, left, -1), (0, right, 1), (1, top, -1), (1, bottom, 1)):
        if not points:
            break
        previous = points[-1]
        previous_inside = (previous[axis] - edge) * sign <= 0
        clipped = []
        for point in points:
            inside = (point[axis] - edge) * sign <= 0
            if inside != previous_inside:
                t = (edge - previous[axis]) / (point[axis] - previous[axis])
                clipped.append(tuple(a + (b - a) * t for a, b in zip(previous, point)))
            if inside:
                clipped.append(point)
            previous, previous_inside = point, inside
        points = clipped
    return points


def draw_window_mesh(polygons, color, image=None, uv=None):
    vertices = []
    for points in polygons:
        for i in range(1, len(points) - 1):
            for x, y in (points[0], points[i], points[i + 1]):
                coords = uv(x, y) if uv is not None else (0, 0)
                vertices.append(sdl2.SDL_Vertex(
                    sdl2.SDL_FPoint(x, y), color, sdl2.SDL_FPoint(*coords)
                ))
    if vertices:
        data = (sdl2.SDL_Vertex * len(vertices))(*vertices)
        texture = image.texture if image is not None else None
        sdl2.SDL_RenderGeometry(p2.renderer, texture, data, len(vertices), None, 0)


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

    @property
    def boarding(self):
        return self.phase in ('return_approach', 'return_boarding')

    def begin_return(self):
        player, expedition = self.game.player, self.game.expedition
        if self.busy or not expedition.outside or not expedition.near_ship(player):
            return False
        self.path = [RAMP_FOOT]
        if player.y + player.FOOT_HEIGHT > SHIP_OBSTACLE.bottom:
            self.path.insert(0, LANDING_POINT)
        self.phase, self.age = 'return_approach', 0.0
        self.dialogue = False
        player.walk_time = 0.0
        return True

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
        if self.phase.startswith('return_'):
            self.update_return(dt)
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

    def update_return(self, dt):
        player = self.game.player
        if self.phase == 'return_approach':
            x, y = self.path[0]
            dx, dy = x - player.x, y - player.y
            distance = hypot(dx, dy)
            travel = RETURN_WALK_SPEED * dt
            if dx or dy:
                if abs(dx) > abs(dy):
                    player.facing = 'right' if dx > 0 else 'left'
                else:
                    player.facing = 'up' if dy > 0 else 'down'
            if distance <= travel:
                player.x, player.y = x, y
                self.path.pop(0)
                if not self.path:
                    self.phase, self.age = 'return_boarding', 0.0
                    player.facing = 'up'
            else:
                player.x += dx * travel / distance
                player.y += dy * travel / distance
            player.moving = True
            player.walk_time += dt
            return

        self.age += dt
        if self.phase == 'return_boarding':
            progress = min(1, self.age / BOARDING_SECONDS)
            player.x = RAMP_FOOT[0] + (LANDER_HATCH[0] - RAMP_FOOT[0]) * progress
            player.y = RAMP_FOOT[1] + (LANDER_HATCH[1] - RAMP_FOOT[1]) * progress
            player.walk_time += dt
            if progress >= 1:
                if not self.game.expedition.return_to_ship(player):
                    player.x, player.y = LANDING_POINT
                    player.moving = False
                    self.reset()
                    return
                player.x, player.y = DOOR_FEET[0], DOOR_FEET[1] + 30
                player.facing = 'down'
                self.phase, self.age = 'return_emerge', 0.0
        elif self.phase == 'return_emerge':
            progress = min(1, self.age / CABIN_ENTRY_SECONDS)
            player.y = DOOR_FEET[1] + 30 - 51 * progress
            player.walk_time += dt
            if progress >= 1:
                player.moving = False
                self.phase, self.age = 'return_close', 0.0
        elif self.age >= DOOR_CLOSE_SECONDS:
            self.reset()

    def draw_player(self, sheet=None):
        player = self.game.player
        if sheet is None:
            sheet = self.game.player_sheet
        opacity = 1
        if self.phase == 'entering':
            opacity = max(0, 1-self.age/.7)
        elif self.phase == 'return_boarding':
            opacity = max(0, 1 - (self.age / BOARDING_SECONDS) ** 2)
        elif self.phase == 'return_emerge':
            opacity = min(1, 2 * self.age / CABIN_ENTRY_SECONDS)
        sdl2.SDL_SetTextureAlphaMod(sheet.texture, round(opacity*255))
        try:
            player.draw(sheet)
        finally:
            sdl2.SDL_SetTextureAlphaMod(sheet.texture, 255)

    def draw_world(self):
        if self.phase == 'opening':
            frame = min(3, int(self.age/.18))
        elif self.phase in ('entering', 'return_emerge'):
            frame = 3
        elif self.phase == 'return_close':
            frame = max(0, 3 - int(self.age * 4 / DOOR_CLOSE_SECONDS))
        else:
            frame = 0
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
        # One opaque polygon covers the Earth baked into the room art. Scanline
        # clips can leave gaps on fractional fullscreen scales.
        draw_window_mesh(WINDOW_TRIANGLES, sdl2.SDL_Color(4, 14, 36, 255))
        for x, y in ((956, 659), (975, 629), (1098, 670), (929, 619), (1000, 650)):
            fill_rect(x, y, 2, 2, (156, 207, 239))
        planet, size = window_body(self.game.expedition)
        if planet is None or size < 1:
            return

        frame = self.planets.frames[PLANETS.index(planet)]['frame']
        image = self.planets.image
        left, top = (coordinate - size / 2 for coordinate in WINDOW_CENTER)
        visible = (clip_polygon_to_rect(points, left, top, left + size, top + size)
                   for points in WINDOW_TRIANGLES)

        def uv(x, y):
            u = frame['x'] + 0.5 + (x - left) / size * (frame['w'] - 1)
            v = frame['y'] + 0.5 + (y - top) / size * (frame['h'] - 1)
            return u / image.w, v / image.h

        draw_window_mesh(visible, sdl2.SDL_Color(255, 255, 255, 255), image, uv)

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
