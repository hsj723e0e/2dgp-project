"""Pixel companion silhouettes and workshop click targets."""

from math import cos, hypot, pi, sin

from inventory_panel import contains
from minions import MINION_POSITIONS, DISPATCH_LABELS
from ui import CYAN, GOLD, INK, MUTED, fill_rect

BODY_PARTS = ((-8, 52, 16, 4), (-12, 36, 24, 16), (-16, 38, 4, 10),
              (12, 38, 4, 10), (-10, 16, 20, 20), (-16, 16, 6, 18),
              (10, 16, 6, 18), (-10, 2, 8, 14), (2, 2, 8, 14))
COLORS = ((78, 205, 190), (241, 187, 83), (173, 137, 235))


def minion_bounds(index):
    x, y = MINION_POSITIONS[index]
    return (x - 42, y - 18, x + 42, y + 90)


def idle_pose(elapsed, index):
    breath = (1-cos(elapsed*2.2+index*1.7))*0.65
    blink = 3.95 <= (elapsed+index*0.83) % 4.8 < 4.1
    return breath, blink


def walking_pose(walk_time, direction):
    phase = walk_time * 9.5
    stride = sin(phase) * 4.5
    left = (direction[0]*stride, direction[1]*stride*0.35 + max(0, cos(phase))*3)
    right = (-direction[0]*stride, -direction[1]*stride*0.35 + max(0, -cos(phase))*3)
    bob = (1-cos(phase*2))*0.45
    return left, right, bob


def draw_walking_leg(x, y, side, foot, color, scale):
    hip = (side*6, 16)
    knee = (side*6 + foot[0]*0.4, 9 + foot[1]*0.5)
    ankle = (side*6 + foot[0], 3 + foot[1])
    points = []
    for start, end in ((hip, knee), (knee, ankle)):
        for step in range(5):
            ratio = step/4
            points.append((x+(start[0]+(end[0]-start[0])*ratio)*scale,
                           y+(start[1]+(end[1]-start[1])*ratio)*scale))
    for px, py in points:
        fill_rect(px-3*scale, py-2*scale, 6*scale, 5*scale, INK)
    for px, py in points:
        fill_rect(px-2*scale, py-scale, 4*scale, 3*scale, color)
    fill_rect(x+(ankle[0]-4)*scale, y+(ankle[1]-2)*scale, 9*scale, 4*scale, INK)


def draw_minion(game, index, x, y, scale=1, walking=False, walk_time=0, walk_direction=(1, 0)):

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
    left_foot, right_foot, bob = walking_pose(walk_time, walk_direction)
    breath, blinking = (0, False) if walking else idle_pose(
        game.state.effective_time-game.state.session_started_at, index)
    if walking:
        y += bob * scale
    body_y = y + breath*scale
    color = COLORS[index]
    for part, (left, bottom, width, height) in enumerate(BODY_PARTS):
        if walking and part >= 7:
            continue
        if walking and part in (5, 6):
            bottom += sin(walk_time*9.5) * (2 if part == 5 else -2)
        if part < 7:
            bottom += breath
        fill_rect(x + left * scale, y + bottom * scale, width * scale, height * scale, INK)
        fill_rect(x + (left + 2) * scale, y + (bottom + 2) * scale,
                  (width - 4) * scale, (height - 4) * scale, color)
    if walking:
        draw_walking_leg(x, y, -1, left_foot, color, scale)
        draw_walking_leg(x, y, 1, right_foot, color, scale)
    fill_rect(x - 9 * scale, body_y + 40 * scale, 18 * scale, 9 * scale, INK)
    eye_height = 1 if blinking else 3
    eye_y = body_y + (44 if blinking else 43)*scale
    for offset in (-5, 3):
        fill_rect(x + offset*scale, eye_y, 3*scale, eye_height*scale, CYAN)
    fill_rect(x - 5 * scale, body_y + 22 * scale, 10 * scale, 8 * scale, INK)
    fill_rect(x - 2 * scale, body_y + 24 * scale, 4 * scale, 4 * scale, CYAN)
    equipped = minion.equipped_items(game.state)
    suit = equipped.get('suit')
    if suit is not None:
        image = game.icons[suit.image]
        # Crop out the helmet and fit the suit below the companion's head.
        body_height = int(image.h * 0.65)
        if walking:
            leg_source_height = int(body_height*0.43)
            leg_height = 38*leg_source_height/body_height
            split = image.w//2
            for side, foot in ((-1, left_foot), (1, right_foot)):
                source_x = 0 if side < 0 else split
                width = split if side < 0 else image.w-split
                image.clip_composite_draw(source_x, 0, width, leg_source_height,
                                           -foot[0]*0.025, '',
                                           x+(side*13+foot[0]*0.6)*scale,
                                           y+(-2+leg_height/2+foot[1]*0.7)*scale,
                                           26*scale, leg_height*scale)
            torso_height = 38-leg_height
            image.clip_composite_draw(0, leg_source_height, image.w,
                                       body_height-leg_source_height,
                                       sin(walk_time*9.5)*0.015, '',
                                       x, y+(-2+leg_height+torso_height/2)*scale,
                                       52*scale, torso_height*scale)
        else:
            image.clip_draw(0, 0, image.w, body_height,
                            x, y+(17+breath/2)*scale, 52*scale, (38+breath)*scale)
    oxygen = equipped.get('oxygen')
    if oxygen is not None:
        game.icons[oxygen.image].draw(x - 19 * scale, body_y + 25 * scale,
                                      22 * scale, 38 * scale)
    drill = equipped.get('drill')
    if drill is not None:
        fill_rect(x + 10 * scale, body_y + 24 * scale, 15 * scale, 5 * scale, color)
        game.icons[drill.image].composite_draw(-pi / 2, '',
                                               x + 27 * scale, body_y + 32 * scale,
                                               43 * scale, 34 * scale)
        fill_rect(x + 22 * scale, body_y + 21 * scale, 4 * scale, 5 * scale, color)


class MinionView:
    def __init__(self, game):
        self.game = game

    def handle_click(self, x, y):
        for index, minion in enumerate(self.game.state.minions):
            bounds = minion_bounds(index)
            if minion.dispatch is not None:
                position = minion.dispatch.position(self.game.state.effective_time)
                if position is not None:
                    px, py = position
                    bounds = (px - 42, py - 18, px + 42, py + 90)
            if contains(bounds, x, y):
                self.game.selected_minion = index
                self.game.feedback = ''
                self.game.player.moving = False
                self.game.player.walk_time = 0.0
                return True
        return False

    def draw(self):
        game = self.game
        now = game.state.effective_time
        for index, home in enumerate(MINION_POSITIONS):
            minion = game.state.minions[index]
            mission = minion.dispatch
            if mission is not None:
                position = mission.position(now)
                if position is None:
                    game.text(home[0]-29, home[1]+15, f'미니언 {index+1}', 15, MUTED)
                    game.text(home[0]-35, home[1]-9, mission.planet.name+' 파견', 15, CYAN)
                    continue
                x, y = position
                phase = mission.phase(now)
                walking = phase in ('departing', 'delivering', 'homing')
                next_position = mission.position(now+0.03)
                if next_position is None:
                    previous_position = mission.position(now-0.03) or position
                    direction = (x-previous_position[0], y-previous_position[1])
                else:
                    direction = (next_position[0]-x, next_position[1]-y)
                length = hypot(*direction)
                direction = (direction[0]/length, direction[1]/length) if length else (1, 0)
                draw_minion(game, index, x, y, 1.15, walking, now-mission.started_at, direction)
                game.text(x-29, y+81, f'미니언 {index+1}', 15, CYAN)
                game.text(x-39, y-9, DISPATCH_LABELS[phase], 15, GOLD)
                continue
            x, y = home
            if contains(minion_bounds(index), *game.mouse):
                fill_rect(x - 40, y - 18, 80, 108, INK, 140)
            draw_minion(game, index, x, y, 1.15)
            game.text(x - 29, y + 81, f'미니언 {index + 1}', 15, MUTED)
            label = '장비 착용' if minion.owned else f'{minion.price:,}'
            game.text(x - 30, y - 9, label, 15, CYAN if minion.owned else GOLD)
