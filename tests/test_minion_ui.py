from airlock import Airlock
import unittest
from math import pi
from types import SimpleNamespace
from unittest.mock import Mock, patch

import sdl2

from exploration_panel import FlightPanel
from exploration import Expedition
from game_state import GameState
from inventory_panel import BAG_ORIGIN, CLOSE_BAG, EQUIPMENT_ORIGIN, slot_bounds
from main import Game
from order_board_view import OrderBoardView
from minion_panel import BUY_BUTTON, MinionPanel
from minion_view import MinionView, draw_minion
from minions import MINION_POSITIONS


class MinionUITests(unittest.TestCase):
    def setUp(self):
        self.game = Game.__new__(Game)
        self.game.airlock = Airlock.__new__(Airlock)
        self.game.airlock.game = self.game
        self.game.airlock.reset()
        self.game.state = GameState(clock=lambda: 0, starter_equipment=True)
        self.game.state.coins = 16000
        self.game.expedition = Expedition(self.game.state)
        self.game.player = SimpleNamespace(moving=True, walk_time=1, update=Mock())
        self.game.selected_minion = None
        self.game.inventory_open = False
        self.game.navigation_open = False
        self.game.active_station = None
        self.game.feedback = ''
        self.game.feedback_success = True
        self.game.workbench_panel = SimpleNamespace(reset=Mock())
        self.game.customer_board = SimpleNamespace(reset=Mock())
        self.game.enhancement_panel = SimpleNamespace(reset=Mock())
        self.game.order_board_view = OrderBoardView(self.game)
        self.game.minion_view = MinionView(self.game)
        self.game.minion_panel = MinionPanel(self.game)
        self.game.flight_panel = FlightPanel(self.game)
        self.game.mouse = (0, 0)

    def click(self, bounds):
        left, bottom, right, top = bounds
        self.game.handle_click((left + right) / 2, (bottom + top) / 2)

    def buy(self, index):
        self.game.handle_click(*MINION_POSITIONS[index])
        self.assertEqual(self.game.selected_minion, index)
        self.click(BUY_BUTTON)
        self.assertTrue(self.game.state.minions[index].owned)

    def test_all_world_targets_purchase_and_repeat_click_opens_equipment(self):
        for index in range(3):
            self.buy(index)
            self.game.close_panel()
            self.game.handle_click(*MINION_POSITIONS[index])
            self.assertEqual(self.game.selected_minion, index)
            self.game.close_panel()
        self.assertEqual(self.game.state.coins, 0)

    def test_insufficient_coins_shows_feedback_without_purchasing(self):
        self.game.state.coins = 999
        self.game.handle_click(*MINION_POSITIONS[0])
        self.click(BUY_BUTTON)
        self.assertFalse(self.game.state.minions[0].owned)
        self.assertFalse(self.game.feedback_success)
        self.assertEqual(self.game.state.coins, 999)

    def test_player_equipment_transfers_to_minion_and_cannot_be_shared(self):
        item = self.game.state.inventory_items()[0]
        self.game.expedition.choose_gear(item)
        self.buy(0)
        self.click(slot_bounds(BAG_ORIGIN, 0, 3))
        self.assertEqual(self.game.expedition.equipped_items(), {})
        self.assertEqual(self.game.state.minions[0].equipped_items(self.game.state)['drill'], item)
        self.assertFalse(self.game.expedition.choose_gear(item))
        self.click(slot_bounds(EQUIPMENT_ORIGIN, 0, 1))
        self.assertTrue(self.game.expedition.choose_gear(item))

    def test_equip_all_categories_and_swap_same_category_from_full_bag(self):
        self.buy(0)
        for index in range(3):
            self.click(slot_bounds(BAG_ORIGIN, 0, 3))
        self.game.state.add_equipment('eq_drill_02', 9)
        self.assertEqual(self.game.state.inventory_free, 0)
        self.click(slot_bounds(BAG_ORIGIN, 0, 3))
        equipped = self.game.state.minions[0].equipped_items(self.game.state)
        self.assertEqual(len(equipped), 3)
        self.assertEqual(equipped['drill'].image, 'eq_drill_02')
        self.click(slot_bounds(EQUIPMENT_ORIGIN, 0, 1))
        self.assertEqual(self.game.state.inventory_used, 9)
        self.assertFalse(self.game.feedback_success)
        self.assertEqual(len(self.game.state.minions[0].equipped_items(self.game.state)), 3)

    def test_modal_pauses_player_and_closes_from_keyboard_or_button(self):
        for key in (sdl2.SDLK_e, sdl2.SDLK_RETURN, sdl2.SDLK_ESCAPE):
            self.game.handle_click(*MINION_POSITIONS[0])
            self.game.update(0.1)
            self.game.player.update.assert_not_called()
            self.game.handle_events([SimpleNamespace(type=sdl2.SDL_KEYDOWN, key=key)])
            self.assertIsNone(self.game.selected_minion)
        self.game.handle_click(*MINION_POSITIONS[0])
        self.click(CLOSE_BAG)
        self.assertIsNone(self.game.selected_minion)

    def test_reset_clears_purchase_and_equipment(self):
        self.buy(0)
        self.click(slot_bounds(BAG_ORIGIN, 0, 3))
        self.game.reset_session()
        self.assertIsNone(self.game.selected_minion)
        self.assertEqual(self.game.state.coins, 100)
        self.assertFalse(any(minion.owned or minion.loadout for minion in self.game.state.minions))

    def test_worn_images_render_and_unequipping_removes_only_selected_overlay(self):
        self.buy(0)
        images = {}
        for index, item in enumerate(self.game.state.inventory_items()):
            images[item.image] = Mock(w=128, h=128)
            self.click(slot_bounds(BAG_ORIGIN, 0, 3))
        self.game.icons = images
        with patch('minion_view.fill_rect'):
            draw_minion(self.game, 0, 850, 65)
        images['eq_suit_01'].clip_draw.assert_called_once()
        images['eq_suit_01'].draw.assert_not_called()
        images['eq_drill_01'].composite_draw.assert_called_once_with(-pi / 2, '', 877, 97, 43, 34)
        images['eq_oxygen_01'].draw.assert_called_once()
        for image in images.values():
            image.reset_mock()
        self.click(slot_bounds(EQUIPMENT_ORIGIN, 0, 1))
        with patch('minion_view.fill_rect'):
            draw_minion(self.game, 0, 850, 65)
        images['eq_drill_01'].composite_draw.assert_not_called()
        images['eq_suit_01'].clip_draw.assert_called_once()
        images['eq_oxygen_01'].draw.assert_called_once()

    def test_silhouette_never_draws_equipped_images_before_purchase(self):
        self.game.icons = {'eq_drill_01': Mock()}
        with patch('minion_view.fill_rect') as fill:
            draw_minion(self.game, 0, 850, 65)
        self.assertGreater(fill.call_count, 0)
        self.game.icons['eq_drill_01'].draw.assert_not_called()

    def test_all_suits_render_below_original_head_in_world_and_preview(self):
        self.buy(0)
        for equipment in ('eq_suit_01', 'eq_suit_02', 'eq_suit_advanced', 'eq_suit_03'):
            if equipment == 'eq_suit_03':
                self.game.state.personal_equipment[equipment] = 0
            else:
                self.game.state.add_equipment(equipment, 1)
            item = next(item for item in self.game.state.inventory_items() if item.image == equipment)
            self.game.state.equip_minion(0, item)
            image = Mock(w=128, h=128)
            self.game.icons = {equipment: image}
            for scale in (1.15, 1.5):
                with patch('minion_view.fill_rect') as fill:
                    draw_minion(self.game, 0, 850, 65, scale)
                source_x, source_y, width, height, x, y, draw_width, draw_height = image.clip_draw.call_args.args
                self.assertEqual((source_x, source_y, width, height), (0, 0, 128, 83))
                self.assertLessEqual(y + draw_height / 2, 65 + 36 * scale)
                image.draw.assert_not_called()
                fill.assert_any_call(850 - 9 * scale, 65 + 40 * scale,
                                     18 * scale, 9 * scale, (12, 24, 38))

    def test_all_drills_rotate_clockwise_at_both_display_scales(self):
        self.buy(0)
        for equipment in ('eq_drill_01', 'eq_drill_02', 'eq_drill_advanced', 'eq_drill_03'):
            if equipment == 'eq_drill_03':
                self.game.state.personal_equipment[equipment] = 0
            elif equipment != 'eq_drill_01':
                self.game.state.add_equipment(equipment, 1)
            item = next(item for item in self.game.state.inventory_items() if item.image == equipment)
            self.game.state.equip_minion(0, item)
            image = Mock()
            self.game.icons = {equipment: image}
            for scale in (1.15, 1.5):
                with patch('minion_view.fill_rect'):
                    draw_minion(self.game, 0, 850, 65, scale)
                image.composite_draw.assert_called_with(-pi / 2, '',
                                                        850 + 27 * scale, 65 + 32 * scale,
                                                        43 * scale, 34 * scale)
                image.draw.assert_not_called()
