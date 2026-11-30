"""Transparent sprite atlases shared by mining, creatures and PixelFX."""

import json
from math import sin, cos
from pico2d import pico2d as p2

ORE_ROWS = {'mat_01': 0, 'mat_02': 1, 'mat_03': 2, 'item_chip': 3, 'item_core': 4}


class SpriteAtlas:
    def __init__(self, path):
        self.image = p2.load_image(str(path.with_suffix('.png')))
        data = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
        self.frames = data['frames']
        self.meta = data.get('meta', {}).get('pixelfx', {})

    def draw_frame(self, index, x, y, scale=1, flip=False, rotation=0):
        entry = self.frames[index]
        rect = entry['frame']
        width, height = rect['w'], rect['h']
        pivot_x, pivot_y = entry.get('pivot', self.meta.get('pivot', (width / 2, height)))
        offset_x = (width / 2 - pivot_x) * scale
        offset_y = (pivot_y-height/2)*scale
        if flip: offset_x = -offset_x
        center_x = x+offset_x*cos(rotation)-offset_y*sin(rotation)
        center_y = y+offset_x*sin(rotation)+offset_y*cos(rotation)
        self.image.clip_composite_draw(rect['x'], self.image.h - rect['y'] - height,
                                       width, height, rotation, 'h' if flip else '',
                                       center_x, center_y,
                                       width * scale, height * scale)

    def draw(self, age, x, y, scale=1, flip=False, loop=None, rotation=0):
        if age < 0:
            return
        frame = int(age * self.meta['fps'])
        looping = self.meta['loop'] if loop is None else loop
        if looping:
            frame %= len(self.frames)
        elif frame >= len(self.frames):
            return
        if rotation:
            self.draw_frame(frame, x, y, scale, flip, rotation)
        else:
            self.draw_frame(frame, x, y, scale, flip)
