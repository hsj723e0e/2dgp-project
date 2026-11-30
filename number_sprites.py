"""Tintable pixel numeral assets for large emphasized numeric UI values."""

import json

import sdl2
from pico2d import pico2d as p2

EMPHASIZED_NUMBER_SIZES = (22, 26, 30)
NUMBER_CHARACTERS = frozenset('0123456789,+-./ ')


def is_asset_number(value, size):
    return (size in EMPHASIZED_NUMBER_SIZES and isinstance(value, str)
            and any(character in '0123456789' for character in value)
            and all(character in NUMBER_CHARACTERS for character in value))


class NumberSprites:
    def __init__(self, path):
        self.image = p2.load_image(str(path.with_suffix('.png')))
        self.glyphs = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))['glyphs']

    def draw(self, x, y, value, size, color, font):
        height = size if value.isdigit() else max(12, round(size*0.86))
        advance = height*0.72
        punctuation = {' ': 0.30, '+': 0.60, '-': 0.50, '.': 0.25, ',': 0.25, '/': 0.45}
        sdl2.SDL_SetTextureColorMod(self.image.texture, *color)
        try:
            for character in value:
                if character in self.glyphs:
                    glyph = self.glyphs[character]
                    width = min(height*0.66, height*glyph['w']/glyph['h'])
                    self.image.clip_draw(glyph['x'], self.image.h-glyph['y']-glyph['h'],
                                         glyph['w'], glyph['h'], x+advance/2, y, width, height)
                    x += advance
                else:
                    if character != ' ':
                        font.draw(x, y, character, color)
                    x += height*punctuation[character]
        finally:
            sdl2.SDL_SetTextureColorMod(self.image.texture, 255, 255, 255)
