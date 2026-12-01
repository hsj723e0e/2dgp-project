import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import sdl2
from airlock import Airlock, CANCEL_EXIT, DOOR_FEET, door_path
from exploration import Expedition, PLANETS, SURFACE_ROOM
from exploration_panel import FlightPanel, LAUNCH, SurfaceView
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

    def test_surface_return_key_walks_to_lander_and_emerges_with_harvest(self):
        self.arrive(2)
        expedition, player = self.game.expedition, self.game.player
        self.game.airlock = self.airlock
        self.game.inventory_open = False
        self.assertTrue(expedition.leave_ship(player)[0])
        self.assertTrue(expedition.harvest_node(expedition.nodes[0]))
        view = SurfaceView(self.game)
        return_key = SimpleNamespace(type=sdl2.SDL_KEYDOWN, key=sdl2.SDLK_e)
        player.x, player.y = 500, 320
        view.handle_event(return_key)
        self.assertFalse(self.airlock.busy)
        player.x, player.y = 239, 386
        view.handle_event(return_key)
        self.assertTrue(expedition.outside)
        self.assertTrue(self.airlock.boarding)
        first_position = player.x, player.y
        observed = set()
        for _ in range(60):
            observed.add(self.airlock.phase)
            if self.airlock.phase == 'return_approach':
                self.assertTrue(player.can_stand(player.x, player.y, SURFACE_ROOM, expedition.obstacles))
            self.airlock.update(.05)
            if not self.airlock.busy:
                break
        self.assertEqual(observed, {'return_approach', 'return_boarding', 'return_emerge', 'return_close'})
        self.assertFalse(expedition.outside)
        self.assertFalse(self.airlock.busy)
        self.assertFalse(player.moving)
        self.assertNotEqual(first_position, (player.x, player.y))
        self.assertEqual(player.x, DOOR_FEET[0])
        self.assertTrue(player.can_stand(player.x, player.y, WALKABLE_ROOM, OBSTACLES))
        self.assertEqual(self.game.state.materials['mat_03'], 1)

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

    def test_first_flight_keeps_window_clear_until_destination_approaches(self):
        from airlock import window_body

        expedition = self.game.expedition
        self.assertEqual(window_body(expedition), (None, 0))
        expedition.destination = PLANETS[1]
        self.assertTrue(expedition.launch()[0])
        self.now += 1
        self.assertEqual(window_body(expedition), (None, 0))
        self.now += 3
        planet, size = window_body(expedition)
        self.assertEqual(planet, PLANETS[1])
        self.assertGreater(size, 0)
        self.assertLess(size, 480)

    def test_window_departure_recedes_then_locked_destination_approaches_and_fills_window(self):
        from airlock import window_body
        self.arrive(2)
        expedition = self.game.expedition
        departure_at = self.now
        expedition.destination = PLANETS[1]
        expedition.launch()
        expedition.destination = PLANETS[8]
        stages = []
        for progress in (0, .25, .49, .5, .75, 1):
            self.now = departure_at + PLANETS[1].flight_seconds*progress
            stages.append(window_body(expedition))
        self.assertEqual([planet for planet, size in stages], [PLANETS[2]]*3+[PLANETS[1]]*3)
        self.assertGreater(stages[0][1], stages[1][1])
        self.assertGreater(stages[1][1], stages[2][1])
        self.assertEqual(stages[3][1], 0)
        self.assertLess(stages[3][1], stages[4][1])
        self.assertLess(stages[4][1], stages[5][1])
        self.assertEqual(stages[5][1], 480)
        expedition.update_flight()
        self.assertEqual(window_body(expedition), (PLANETS[1], 480))

    def test_next_trip_uses_current_arrived_planet_as_departure(self):
        self.arrive(1)
        expedition = self.game.expedition
        expedition.destination = PLANETS[3]
        self.assertTrue(expedition.launch()[0])
        self.assertEqual(expedition.flight_origin, PLANETS[1])
        self.assertEqual(expedition.flight_destination, PLANETS[3])
        self.assertIsNone(expedition.planet)


if __name__ == '__main__':
    unittest.main()
