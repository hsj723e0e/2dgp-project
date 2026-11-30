import json
from pathlib import Path
import struct
import unittest
from unittest.mock import Mock, patch

from main import Game
from number_sprites import NumberSprites, is_asset_number


class NumberSpriteTests(unittest.TestCase):
    def test_only_large_numeric_values_use_assets(self):
        for value in ('0', '991', '99,999', '+13', '4 / 9', '10.8'):
            self.assertTrue(is_asset_number(value, 22))
            self.assertTrue(is_asset_number(value, 26))
        for value, size in (('991', 15), ('991', 18), ('작업대 1', 26),
                            ('남은 시간 19:59', 22), ('19:59', 22),
                            ('보유 999', 22), ('１', 22), ('', 22), ('+', 22)):
            self.assertFalse(is_asset_number(value, size))

    def test_game_text_routes_emphasized_counts_and_regular_text_correctly(self):
        game = Game.__new__(Game)
        game.fonts = {15: Mock(), 18: Mock(), 22: Mock(), 26: Mock()}
        game.number_sprites = Mock()
        game.text(10, 20, '991', 22, (103, 236, 210))
        game.number_sprites.draw.assert_called_once_with(10, 20, '991', 22, (103, 236, 210), game.fonts[22])
        game.text(10, 20, '재료 1', 22)
        game.fonts[22].draw.assert_called_once()
        game.text(10, 20, '991', 15)
        game.fonts[15].draw.assert_called_once()

    def test_tinted_glyphs_render_and_restore_texture_color(self):
        sprites = NumberSprites.__new__(NumberSprites)
        sprites.image = Mock(h=200)
        sprites.glyphs = {'9': {'x': 10, 'y': 20, 'w': 30, 'h': 50},
                          '1': {'x': 50, 'y': 20, 'w': 20, 'h': 50}}
        font = Mock()
        with patch('number_sprites.sdl2.SDL_SetTextureColorMod') as tint:
            sprites.draw(0, 20, '991', 22, (103, 236, 210), font)
        self.assertEqual(sprites.image.clip_draw.call_count, 3)
        self.assertEqual(sprites.image.clip_draw.call_args_list[0].args[:4], (10, 130, 30, 50))
        positions = [call.args[4] for call in sprites.image.clip_draw.call_args_list]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(tint.call_args_list[0].args[1:], (103, 236, 210))
        self.assertEqual(tint.call_args_list[-1].args[1:], (255, 255, 255))
        font.draw.assert_not_called()

    def test_numeric_separators_use_regular_font_alongside_sprite_digits(self):
        sprites = NumberSprites.__new__(NumberSprites)
        sprites.image = Mock(h=200)
        sprites.glyphs = {'1': {'x': 10, 'y': 20, 'w': 30, 'h': 50}}
        font = Mock()
        with patch('number_sprites.sdl2.SDL_SetTextureColorMod'):
            sprites.draw(0, 20, '+1 / 1.1', 22, (255, 255, 255), font)
        self.assertEqual(sprites.image.clip_draw.call_count, 3)
        self.assertEqual([call.args[2] for call in font.draw.call_args_list], ['+', '/', '.'])

    def test_all_ten_digit_regions_fit_the_transparent_sheet(self):
        assets = Path(__file__).resolve().parents[1] / 'asset'
        png = (assets / 'ui_number_digits.png').read_bytes()
        width, height = struct.unpack('>II', png[16:24])
        glyphs = json.loads((assets / 'ui_number_digits.json').read_text(encoding='utf-8'))['glyphs']
        self.assertEqual(set(glyphs), set('0123456789'))
        for glyph in glyphs.values():
            self.assertGreater(glyph['w'], 0)
            self.assertGreater(glyph['h'], 0)
            self.assertLessEqual(glyph['x']+glyph['w'], width)
            self.assertLessEqual(glyph['y']+glyph['h'], height)
