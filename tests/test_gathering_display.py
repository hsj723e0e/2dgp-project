from types import SimpleNamespace
import unittest
from unittest.mock import patch

from dispatch_panel import draw_gathering_status, gathering_count_weight
from exploration import PLANETS
from minions import MinionDispatch


class GatheringDisplayTests(unittest.TestCase):
    def test_each_view_occupies_five_second_slots_with_crossfade(self):
        for elapsed, expected in ((0, 0), (4.99, 0), (5, 0), (5.225, 0.5),
                                  (5.45, 1), (9.99, 1), (10, 1), (10.225, 0.5),
                                  (10.45, 0), (14.99, 0), (15.225, 0.5)):
            self.assertAlmostEqual(gathering_count_weight(elapsed), expected, places=6)

    def test_transition_is_continuous_and_bounded_at_cycle_edges(self):
        for boundary in (5, 5.45, 10, 10.45, 15, 20):
            before = gathering_count_weight(boundary-0.00001)
            after = gathering_count_weight(boundary+0.00001)
            self.assertLess(abs(after-before), 0.001)
        for step in range(2000):
            value = gathering_count_weight(step/100)
            self.assertGreaterEqual(value, 0)
            self.assertLessEqual(value, 1)

    def test_count_is_actual_whole_resources_and_matches_final_loot(self):
        mission = MinionDispatch(0, PLANETS[5], 0, 20, 5)
        half = mission.gathering_at+10
        self.assertEqual(sum(mission.gathered_resources(half).values()), 4)
        mission.recalled_at = half
        self.assertEqual(mission.loot(), mission.gathered_resources(half))
        self.assertEqual(mission.gathered_resources(mission.home_at), mission.loot())

    def test_remaining_time_and_count_crossfade_in_the_same_bar(self):
        mission = MinionDispatch(0, PLANETS[5], 0, 20, 5)
        bounds = (0, 0, 180, 26)
        with patch('dispatch_panel.fill_rect'), patch('dispatch_panel.draw_fading_status') as text:
            draw_gathering_status(SimpleNamespace(), mission, bounds, mission.gathering_at+5.225)
        timer, count = text.call_args_list
        self.assertTrue(timer.args[1].startswith('남은 시간 '))
        self.assertEqual(count.args[1], '채집량 2/10')
        self.assertAlmostEqual(timer.args[3], 0.5)
        self.assertAlmostEqual(count.args[3], 0.5)
        self.assertEqual(timer.args[2], count.args[2])

    def test_multiple_minions_show_combined_collected_and_target_amounts(self):
        missions = [MinionDispatch(index, PLANETS[5], 0, 20, 5) for index in range(3)]
        now = missions[0].gathering_at+6
        expected = sum(sum(mission.gathered_resources(now).values()) for mission in missions)
        with patch('dispatch_panel.fill_rect'), patch('dispatch_panel.draw_fading_status') as text:
            draw_gathering_status(SimpleNamespace(), missions[0], (0, 0, 180, 26), now, missions)
        self.assertEqual(text.call_args_list[1].args[1], f'채집량 {expected}/30')
        self.assertEqual(text.call_args_list[1].args[3], 1)

    def test_returning_minion_shows_return_status_instead_of_gathering_cycle(self):
        mission = MinionDispatch(0, PLANETS[5], 0, 20, 5)
        with patch('dispatch_panel.fill_rect'), patch('dispatch_panel.draw_fading_status') as text:
            draw_gathering_status(SimpleNamespace(), mission, (0, 0, 180, 26), mission.return_at+1)
        text.assert_called_once()
        self.assertTrue(text.call_args.args[1].startswith('우주선 귀환 중'))
        self.assertEqual(text.call_args.args[3], 1)
