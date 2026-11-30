import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import sdl2
from airlock import Airlock, CANCEL_EXIT, DOOR_FEET, door_path
from exploration import Expedition, PLANETS
from exploration_panel import FlightPanel, LAUNCH
from game_state import GameState
from player import Player
from workshop import WALKABLE_ROOM, OBSTACLES


class AirlockTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        state = GameState(clock=lambda: self.now, starter_equipment=True)
        expedition = Expedition(state)
        for item in state.inventory_items():
            expedition.choose_gear(item)
        self.game = SimpleNamespace(state=state, expedition=expedition, player=Player(),
                                    navigation_open=True, mouse=(0, 0))
        self.airlock = Airlock.__new__(Airlock)
        self.airlock.game = self.game
        self.airlock.reset()

    def arrive(self, index=1):
        expedition = self.game.expedition
        expedition.destination = PLANETS[index]
        self.assertTrue(expedition.launch()[0])
        self.now += PLANETS[index].flight_seconds
        expedition.update_flight()

    def test_successful_launch_closes_navigation_but_failed_launch_keeps_it_open(self):
        panel = FlightPanel(self.game)
        self.game.expedition.loadout.clear()
        panel.handle_click((LAUNCH[0]+LAUNCH[2])/2, (LAUNCH[1]+LAUNCH[3])/2)
        self.assertTrue(self.game.navigation_open)
        for item in self.game.state.inventory_items():
            self.game.expedition.choose_gear(item)
        panel.handle_click((LAUNCH[0]+LAUNCH[2])/2, (LAUNCH[1]+LAUNCH[3])/2)
        self.assertFalse(self.game.navigation_open)
        self.assertTrue(self.game.expedition.flying)

    def test_door_requires_arrival_and_three_equipment_items(self):
        self.assertFalse(self.airlock.confirm())
        self.arrive()
        self.game.expedition.loadout.pop('oxygen')
        self.assertFalse(self.airlock.confirm())
        self.assertFalse(self.airlock.busy)
        self.assertFalse(self.game.expedition.outside)

    def test_exit_walks_around_board_opens_door_then_enters_actual_planet(self):
        self.arrive()
        self.airlock.open()
        self.assertTrue(self.airlock.dialogue)
        self.assertTrue(self.airlock.confirm())
        self.assertFalse(self.airlock.dialogue)
        observed = set()
        for _ in range(250):
            phase = self.airlock.phase
            observed.add(phase)
            if phase in ('walking', 'opening'):
                self.assertTrue(self.game.player.can_stand(self.game.player.x, self.game.player.y,
                                                          WALKABLE_ROOM, OBSTACLES))
            self.now += .05
            self.airlock.update(.05)
            if self.game.expedition.outside:
                break
        self.assertTrue(self.game.expedition.outside)
        self.assertEqual(self.game.expedition.planet, PLANETS[1])
        self.assertEqual(observed, {'walking', 'opening', 'entering'})
        self.assertFalse(self.airlock.busy)

    def test_path_reaches_door_from_both_sides_of_workshop(self):
        for x, y in ((640, 220), (250, 150), (1000, 150), (640, 378)):
            player = Player(x, y)
            path = door_path(player)
            self.assertIsNotNone(path)
            self.assertEqual(path[-1], DOOR_FEET)
            self.assertTrue(all(player.can_stand(*point, WALKABLE_ROOM, OBSTACLES) for point in path))

    def test_cancel_keeps_player_inside_without_starting_animation(self):
        self.arrive()
        self.airlock.open()
        left, bottom, right, top = CANCEL_EXIT
        self.airlock.handle_event(SimpleNamespace(type=sdl2.SDL_MOUSEBUTTONDOWN,
            button=sdl2.SDL_BUTTON_LEFT, x=(left+right)/2, y=720-(bottom+top)/2))
        self.assertFalse(self.airlock.dialogue)
        self.assertFalse(self.airlock.busy)
        self.assertFalse(self.game.expedition.outside)

    def test_session_ending_during_animation_cancels_exit(self):
        self.arrive()
        self.assertTrue(self.airlock.confirm())
        self.now = self.game.state.session_end_at
        self.airlock.update(.05)
        self.assertFalse(self.airlock.busy)
        self.assertFalse(self.game.expedition.outside)

    def test_choosing_another_destination_does_not_allow_door_exit(self):
        self.arrive(5)
        self.game.expedition.destination = PLANETS[8]
        self.assertFalse(self.airlock.confirm())
        self.assertFalse(self.airlock.busy)
        self.assertEqual(self.game.expedition.planet, PLANETS[5])


if __name__ == '__main__':
    unittest.main()
