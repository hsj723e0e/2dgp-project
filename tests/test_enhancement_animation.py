import json
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import sdl2

from enhancement_panel import (ACTION, CLOSE, BASIC_INVENTORY_ORIGIN, EnhancementPanel,
                               ENHANCEMENT_ANIMATION_TIME, HAMMER_IMPACT_TIME, hammer_pose)
from game_state import GameState, EquipmentUnit, basic_upgrade_cost
from inventory_panel import slot_bounds


class EnhancementAnimationTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        state = GameState(clock=lambda: self.now, starter_equipment=True)
        self.game = SimpleNamespace(state=state, feedback='', feedback_success=True, close_panel=Mock())
        self.panel = EnhancementPanel(self.game)
        self.unit = state.available_units('eq_drill_01')[0]
        self.panel.selected_unit_id = self.unit.identifier

    def click(self, bounds):
        left, bottom, right, top = bounds
        self.panel.handle_click((left+right)/2, (bottom+top)/2)

    def test_rapid_clicks_and_space_upgrade_immediately_and_restart_animation(self):
        self.game.state.coins = 1000
        self.click(ACTION)
        self.assertEqual(self.unit.level, 1)
        self.now = 0.1
        self.click(ACTION)
        self.assertEqual(self.unit.level, 2)
        self.assertEqual(self.panel.animation.started_at, 0.1)
        self.panel.handle_key(sdl2.SDLK_SPACE)
        self.assertEqual(self.unit.level, 3)
        self.panel.perform_action()
        self.assertEqual(self.unit.level, 4)
        self.assertEqual(self.game.state.coins, 1000-(12+20+32+55))
        self.assertTrue(self.panel.animating)

    def test_rapid_clicks_stop_at_maximum_without_extra_charges(self):
        self.game.state.coins = 10000
        for _ in range(20):
            self.click(ACTION)
        self.assertEqual(self.unit.level, 5)
        self.assertEqual(self.game.state.coins, 10000-sum(basic_upgrade_cost(EquipmentUnit(0, 'eq_drill_01', level)) for level in range(5)))

    def test_rapid_clicks_stop_when_funds_run_out(self):
        for _ in range(10):
            self.click(ACTION)
        self.assertEqual(self.unit.level, 3)
        self.assertEqual(self.game.state.coins, 36)

    def test_failed_upgrade_and_max_level_never_start_animation(self):
        self.game.state.coins = 0
        self.click(ACTION)
        self.assertIsNone(self.panel.animation)
        self.assertEqual(self.unit.level, 0)
        self.game.state.coins = 100
        self.unit.level = 5
        self.click(ACTION)
        self.assertIsNone(self.panel.animation)
        self.assertEqual(self.game.state.coins, 100)

    def test_tab_and_equipment_selection_stay_locked_during_animation(self):
        self.click(ACTION)
        self.panel.handle_key(sdl2.SDLK_TAB)
        self.panel.select_mode('personal')
        self.assertEqual(self.panel.mode, 'basic')
        left, bottom, right, top = slot_bounds(BASIC_INVENTORY_ORIGIN, 1, 3)
        self.panel.handle_click((left+right)/2, (bottom+top)/2)
        self.assertEqual(self.panel.selected_unit_id, self.unit.identifier)

    def test_closing_or_resetting_does_not_lose_or_repeat_upgrade(self):
        self.click(ACTION)
        self.click(CLOSE)
        self.game.close_panel.assert_called_once()
        self.panel.reset()
        self.assertIsNone(self.panel.animation)
        self.assertEqual(self.unit.level, 1)
        self.assertEqual(self.game.state.coins, 88)

    def test_inventory_and_button_update_immediately_during_animation(self):
        self.click(ACTION)
        self.game.text = Mock()
        self.game.draw_button = Mock()
        self.game.mouse = (0, 0)
        with patch('enhancement_panel.draw_grid') as grid, patch('enhancement_panel.fill_rect'), \
             patch('enhancement_panel.draw_item_icon'), patch('enhancement_panel.quantity_badge'):
            self.panel.draw_basic()
            items = grid.call_args.args[2]
            self.assertEqual(next(item.level for item in items if item.unit_id == self.unit.identifier), 1)
            self.game.draw_button.assert_called_with(ACTION, '코인으로 강화', True)
            self.now = HAMMER_IMPACT_TIME
            self.panel.draw_basic()
            items = grid.call_args.args[2]
            self.assertEqual(next(item.level for item in items if item.unit_id == self.unit.identifier), 1)

    def test_hammer_moves_from_lower_right_overhead_to_selected_item(self):
        start = hammer_pose(0)
        raised = hammer_pose(0.4)
        hit = hammer_pose(HAMMER_IMPACT_TIME)
        self.assertEqual(start[:2], (1140, 150))
        self.assertGreater(raised[1], hit[1])
        self.assertGreater(raised[0], hit[0])
        self.assertEqual(hit[:2], (816, 438))
        self.assertAlmostEqual(hit[2], 0)
        self.assertAlmostEqual(hit[3], 1)
        self.assertEqual(hammer_pose(1.8)[3], 0)

    def test_particle_sheets_are_packaged_and_rectangles_are_in_bounds(self):
        assets = Path(__file__).resolve().parents[1] / 'asset'
        self.assertTrue((assets / 'ui_enhancement_hammer.png').is_file())
        for name in ('hammer-smash', 'level-up'):
            png = (assets / 'pixelfx' / (name+'.png')).read_bytes()
            width, height = struct.unpack('>II', png[16:24])
            data = json.loads((assets / 'pixelfx' / (name+'.json')).read_text(encoding='utf-8'))
            for entry in data['frames']:
                rect = entry['frame']
                self.assertLessEqual(rect['x']+rect['w'], width)
                self.assertLessEqual(rect['y']+rect['h'], height)
