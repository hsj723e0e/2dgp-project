from math import pi
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from exploration import Expedition
from exploration_panel import SurfaceView
from game_state import GameState
from minion_view import draw_minion, idle_pose, walking_pose
from player import Player


class AnimationRefinementTests(unittest.TestCase):
    def test_walk_cycles_alternate_feet_and_have_small_body_bob(self):
        for direction in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            left, right, bob = walking_pose(0.1, direction)
            next_left, next_right, next_bob = walking_pose(0.1+pi/9.5, direction)
            for actual, expected in zip(left, next_right):
                self.assertAlmostEqual(actual, expected)
            for actual, expected in zip(right, next_left):
                self.assertAlmostEqual(actual, expected)
            self.assertLessEqual(bob, 0.9)
            self.assertAlmostEqual(bob, next_bob)

    def test_suited_walking_animates_two_legs_and_torso_separately(self):
        state = GameState(clock=lambda: 0)
        state.coins = 1000
        state.buy_minion(0)
        state.personal_equipment['eq_suit_03'] = 0
        state.equip_minion(0, state.inventory_items()[0])
        suit = Mock(w=128, h=128)
        game = SimpleNamespace(state=state, icons={'eq_suit_03': suit})
        with patch('minion_view.fill_rect'):
            draw_minion(game, 0, 100, 100, walking=True, walk_time=0.1)
        self.assertEqual(suit.clip_composite_draw.call_count, 3)
        left, right, torso = suit.clip_composite_draw.call_args_list
        self.assertEqual(left.args[0], 0)
        self.assertEqual(right.args[0], 64)
        self.assertGreater(torso.args[1], 0)
        self.assertAlmostEqual(left.args[4], -right.args[4])
        suit.clip_draw.assert_not_called()

    def test_player_drill_rotates_through_windup_strike_and_recovery(self):
        state = GameState(clock=lambda: 0, starter_equipment=True)
        expedition = Expedition(state)
        for item in state.inventory_items():
            expedition.choose_gear(item)
        player = Player()
        expedition.planet = expedition.destination
        expedition.leave_ship(player)
        expedition.aliens = []
        expedition.attack(player)
        drill = Mock()
        game = SimpleNamespace(expedition=expedition, player=player,
                               explorer_sheet=Mock(h=384), icons={'eq_drill_01': drill})
        view = SurfaceView(game)
        with patch('exploration_panel.fill_rect'):
            for time in (0.02, 0.16, 0.32):
                expedition.surface_time = time
                view.draw_attacking_player()
        angles = [call.args[0] for call in drill.composite_draw.call_args_list]
        self.assertEqual(len(set(angles)), 3)
        self.assertEqual(game.explorer_sheet.clip_composite_draw.call_count, 3)

    def test_idle_pose_breathes_and_each_minion_has_a_different_phase(self):
        self.assertEqual(idle_pose(0, 0), (0, False))
        self.assertGreater(idle_pose(1, 0)[0], 0)
        self.assertNotEqual(idle_pose(1, 0)[0], idle_pose(1, 1)[0])
        self.assertTrue(idle_pose(4, 0)[1])
        self.assertFalse(idle_pose(4, 1)[1])
        for tick in range(100):
            breath, _ = idle_pose(tick/10, 0)
            self.assertGreaterEqual(breath, 0)
            self.assertLessEqual(breath, 1.3)

    def test_idle_keeps_feet_planted_and_blinks_the_eyes(self):
        now = [0.0]
        state = GameState(clock=lambda: now[0])
        state.coins = 1000
        state.buy_minion(0)
        game = SimpleNamespace(state=state, icons={})
        now[0] = 4
        breath, _ = idle_pose(4, 0)
        with patch('minion_view.fill_rect') as fill:
            draw_minion(game, 0, 100, 100)
        fill.assert_any_call(90, 102, 8, 14, (12, 24, 38))
        fill.assert_any_call(102, 102, 8, 14, (12, 24, 38))
        fill.assert_any_call(90, 100+16+breath, 20, 20, (12, 24, 38))
        fill.assert_any_call(95, 100+breath+44, 3, 1, (103, 236, 210))

    def test_idle_equipment_follows_body_and_suit_boots_stay_on_ground(self):
        now = [0.0]
        state = GameState(clock=lambda: now[0], starter_equipment=True)
        state.coins = 1000
        state.buy_minion(0)
        for item in tuple(state.inventory_items()):
            state.equip_minion(0, item)
        icons = {image: Mock(w=128, h=128) for image in ('eq_drill_01', 'eq_suit_01', 'eq_oxygen_01')}
        game = SimpleNamespace(state=state, icons=icons)
        now[0] = 0.7
        breath, _ = idle_pose(0.7, 0)
        with patch('minion_view.fill_rect'):
            draw_minion(game, 0, 100, 100)
        suit = icons['eq_suit_01'].clip_draw.call_args.args
        self.assertAlmostEqual(suit[5]-suit[7]/2, 98)
        self.assertAlmostEqual(icons['eq_drill_01'].composite_draw.call_args.args[3], 132+breath)
        self.assertAlmostEqual(icons['eq_oxygen_01'].draw.call_args.args[1], 125+breath)
