import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import sdl2

from exploration import Expedition
from game_state import GameState
from inventory_panel import BAG_ORIGIN, CLOSE_BAG, EQUIPMENT_ORIGIN, slot_bounds
from main import Game
from minion_panel import BUY_BUTTON, MinionPanel
from minion_view import MinionView, draw_minion
from minions import MINION_POSITIONS


class MinionUITests(unittest.TestCase):
    def setUp(self):
        self.game = Game.__new__(Game)
        self.game.state = GameState(clock=lambda: 0, starter_equipment=True)
        self.game.state.coins = 16000
        self.game.expedition = Expedition(self.game.state)
        self.game.player = SimpleNamespace(moving=True, walk_time=1, update=Mock())
        self.game.selected_minion = None
        self.game.inventory_open = False
        self.game.navigation_open = False
        self.game.order_board_view = SimpleNamespace(click_world=Mock(return_value=False))
        self.game.airlock = SimpleNamespace(dialogue=False, busy=False, reset=Mock())
        self.game.active_station = None
        self.game.feedback = ''
        self.game.feedback_success = True
        self.game.workbench_panel = SimpleNamespace(reset=Mock())
        self.game.customer_board = SimpleNamespace(reset=Mock())
        self.game.enhancement_panel = SimpleNamespace(reset=Mock())
        self.game.minion_view = MinionView(self.game)
        self.game.minion_panel = MinionPanel(self.game)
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
            self.click(slot_bounds(BAG_ORIGIN, index, 3))
        self.game.state.add_equipment('eq_drill_02', 6)
        self.assertEqual(self.game.state.inventory_free, 0)
        self.click(slot_bounds(BAG_ORIGIN, 3, 3))
        equipped = self.game.state.minions[0].equipped_items(self.game.state)
        self.assertEqual(len(equipped), 3)
        self.assertEqual(equipped['drill'].image, 'eq_drill_02')
        self.click(slot_bounds(EQUIPMENT_ORIGIN, 0, 1))
        self.assertEqual(self.game.state.inventory_used, 9)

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
            images[item.image] = Mock()
            self.click(slot_bounds(BAG_ORIGIN, index, 3))
        self.game.icons = images
        with patch('minion_view.fill_rect'):
            draw_minion(self.game, 0, 850, 65)
        for image in images.values():
            image.draw.assert_called_once()
            image.reset_mock()
        self.click(slot_bounds(EQUIPMENT_ORIGIN, 0, 1))
        with patch('minion_view.fill_rect'):
            draw_minion(self.game, 0, 850, 65)
        images['eq_drill_01'].draw.assert_not_called()
        images['eq_suit_01'].draw.assert_called_once()
        images['eq_oxygen_01'].draw.assert_called_once()

    def test_silhouette_never_draws_equipped_images_before_purchase(self):
        self.game.icons = {'eq_drill_01': Mock()}
        with patch('minion_view.fill_rect') as fill:
            draw_minion(self.game, 0, 850, 65)
        self.assertGreater(fill.call_count, 0)
        self.game.icons['eq_drill_01'].draw.assert_not_called()
