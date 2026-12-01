import unittest
from types import SimpleNamespace
from unittest.mock import Mock

import sdl2

from dispatch_panel import DISPATCH_BUTTON, DISPATCH_CLOSE, dispatch_send_bounds, planet_missions, recall_bounds
from exploration import PLANETS
from exploration_panel import FlightPanel, planet_bounds
from game_state import GameState
from minions import (DOOR_POSITION, MATERIAL_STORAGE_POSITION, MINION_POSITIONS,
                     departure_route, delivery_route, home_route, route_duration, route_position)
from player import Player
from workshop import WALKABLE_ROOM, OBSTACLES


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.state = GameState(clock=lambda: self.now, starter_equipment=True)
        self.state.resource_storage = dict.fromkeys(self.state.resource_storage, 0)
        self.state.coins = 16000
        for index in range(3):
            self.state.buy_minion(index)

    def send(self, index=0, planet=PLANETS[5], prepared=True):
        if prepared and not self.state.minions[index].loadout:
            for category in ('drill','suit','oxygen'):
                image=f'eq_{category}_advanced'
                self.state.add_equipment(image,1)
                item=next(item for item in self.state.inventory_items() if item.image==image)
                self.assertTrue(self.state.equip_minion(index,item)[0])
        self.assertTrue(self.state.start_minion_dispatch(index, planet)[0])
        return self.state.minions[index].dispatch

    def test_empty_equipment_can_dispatch_and_duplicate_is_rejected(self):
        mission = self.send(prepared=False)
        self.assertEqual(self.state.minions[0].loadout, {})
        self.assertEqual(mission.quantity, 5)
        self.assertFalse(self.state.start_minion_dispatch(0, PLANETS[2])[0])
        self.assertIs(self.state.minions[0].dispatch, mission)

    def test_unowned_invalid_planet_index_and_expired_session(self):
        self.assertFalse(self.state.start_minion_dispatch(True, PLANETS[0])[0])
        self.assertFalse(self.state.start_minion_dispatch(-1, PLANETS[0])[0])
        self.assertFalse(self.state.start_minion_dispatch(0, 'saturn')[0])
        self.state.minions[1].owned = False
        self.assertFalse(self.state.start_minion_dispatch(1, PLANETS[0])[0])
        self.now = 1200
        self.assertFalse(self.state.start_minion_dispatch(0, PLANETS[0])[0])

    def test_departure_gathering_return_storage_and_home_positions(self):
        mission = self.send()
        self.assertEqual(mission.phase(0), 'departing')
        self.assertEqual(mission.position(0), MINION_POSITIONS[0])
        self.assertIsNone(mission.position(mission.door_at))
        self.assertEqual(mission.phase(mission.gathering_at), 'gathering')
        self.assertEqual(mission.progress(mission.gathering_at), 0)
        self.assertAlmostEqual(mission.progress(mission.gathering_at + mission.gather_seconds / 2), 0.5)
        self.assertEqual(mission.phase(mission.return_at), 'returning')
        self.assertEqual(mission.position(mission.return_door_at), DOOR_POSITION)
        self.assertEqual(mission.position(mission.storage_at), MATERIAL_STORAGE_POSITION)
        self.assertEqual(mission.phase(mission.storage_at), 'unloading')
        self.assertEqual(mission.position(mission.home_at), MINION_POSITIONS[0])

    def test_storage_reward_is_exactly_once_and_never_uses_bag(self):
        mission = self.send()
        self.state.add_equipment('eq_drill_01', 6)
        bag = self.state.inventory_items()
        self.now = mission.storage_at - 0.001
        self.state.update_minion_dispatches()
        self.assertTrue(all(self.state.resource_storage[resource] == 0 for resource in mission.planet.resources))
        self.now = mission.storage_at
        for _ in range(3):
            self.state.update_minion_dispatches()
        self.assertEqual(self.state.inventory_items(), bag)
        for resource in mission.planet.resources:
            self.assertEqual(self.state.resource_storage[resource], mission.quantity)
        self.assertFalse(self.state.minion_return_pending)
        self.now = mission.home_at
        self.state.update_minion_dispatches()
        self.assertIsNone(self.state.minions[0].dispatch)
        self.assertTrue(self.state.minion_return_pending)
        self.state.minion_return_pending = False
        self.assertTrue(self.state.start_minion_dispatch(0, PLANETS[2])[0])
        self.assertFalse(self.state.minion_return_pending)

    def test_large_clock_jump_settles_three_missions_once(self):
        missions = [self.send(index) for index in range(3)]
        self.now = max(mission.home_at for mission in missions) + 5
        self.state.update_minion_dispatches()
        self.state.update_minion_dispatches()
        self.assertTrue(all(minion.dispatch is None for minion in self.state.minions))
        for resource in PLANETS[5].resources:
            self.assertEqual(self.state.resource_storage[resource], sum(m.quantity for m in missions))

    def test_gear_boosts_work_and_stays_locked_until_home(self):
        self.state.personal_equipment.update(eq_drill_03=5, eq_suit_03=5, eq_oxygen_03=5)
        for item in tuple(self.state.inventory_items()):
            if item.image.endswith('_03'):
                self.state.equip_minion(0, item)
        enhanced = self.send(0)
        basic = self.send(1,prepared=False)
        self.assertLess(enhanced.gather_seconds, basic.gather_seconds)
        self.assertGreater(enhanced.quantity, basic.quantity)
        self.assertFalse(self.state.unequip_minion(0, 'suit')[0])
        self.assertFalse(self.state.equip_minion(0, self.state.inventory_items()[0])[0])
        self.now = enhanced.home_at
        self.state.update_minion_dispatches()
        self.assertTrue(self.state.unequip_minion(0, 'suit')[0])

    def test_basic_equipment_also_improves_the_dispatch(self):
        for item in tuple(self.state.inventory_items()):
            self.state.equip_minion(0, item)
        equipped = self.send(0)
        unequipped = self.send(1,prepared=False)
        self.assertLess(equipped.gather_seconds, unequipped.gather_seconds)
        self.assertGreater(equipped.quantity, unequipped.quantity)

    def test_recall_at_partial_progress_returns_only_collected_resources(self):
        mission = self.send()
        self.assertFalse(self.state.recall_minion(0)[0])
        self.now = mission.gathering_at + mission.gather_seconds * 0.6
        self.assertTrue(self.state.recall_minion(0)[0])
        self.assertEqual(mission.phase(self.now), 'returning')
        self.assertFalse(self.state.recall_minion(0)[0])
        self.now = mission.home_at
        self.state.update_minion_dispatches()
        for resource in mission.planet.resources:
            self.assertEqual(self.state.resource_storage[resource], int(mission.quantity*.6))

    def test_session_deadline_never_pays_a_delivery_after_the_deadline(self):
        self.now = 1190
        mission = self.send()
        self.now = mission.home_at + 20
        self.state.finish_session()
        self.assertFalse(mission.delivered)
        self.assertTrue(all(self.state.resource_storage[resource] == 0 for resource in mission.planet.resources))
        self.state.update_minion_dispatches()
        self.assertFalse(mission.delivered)

    def test_session_deadline_settles_already_arrived_deliveries_once(self):
        mission = self.send()
        self.now = 1200
        self.state.finish_session()
        self.state.update_minion_dispatches()
        for resource in mission.planet.resources:
            self.assertEqual(self.state.resource_storage[resource], mission.quantity)

    def test_routes_avoid_workshop_obstacles_and_move_continuously(self):
        player = Player()
        for index in range(3):
            for route in (departure_route(index), delivery_route(), home_route(index)):
                duration = route_duration(route)
                previous = route_position(route, 0)
                for sample in range(1, 101):
                    point = route_position(route, duration * sample / 100)
                    self.assertTrue(player.can_stand(*point, WALKABLE_ROOM, OBSTACLES), point)
                    self.assertLessEqual(((point[0]-previous[0])**2 + (point[1]-previous[1])**2)**0.5,
                                         duration * 190 / 100 + 0.01)
                    previous = point


class DispatchUITests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        state = GameState(clock=lambda: self.now, starter_equipment=True)
        state.coins = 16000
        for index in range(3):
            state.buy_minion(index)
        expedition = SimpleNamespace(destination=PLANETS[5], flying=False, announce=Mock())
        self.game = SimpleNamespace(state=state, expedition=expedition, navigation_open=True,
                                    feedback='', feedback_success=True, mouse=(0, 0), audio=Mock())
        self.panel = FlightPanel(self.game)

    def click(self, bounds):
        left, bottom, right, top = bounds
        self.panel.handle_click((left+right)/2, (bottom+top)/2)

    def test_send_button_opens_selection_and_dispatches_without_player_equipment(self):
        self.click(DISPATCH_BUTTON)
        self.assertTrue(self.panel.dispatch_open)
        self.assertEqual(self.panel.dispatch_planet, PLANETS[5])
        self.game.audio.play.assert_not_called()
        self.click(dispatch_send_bounds(1))
        self.game.audio.play.assert_called_once_with("minion_dispatch")
        self.assertFalse(self.panel.dispatch_open)
        self.assertFalse(self.game.navigation_open)
        self.assertEqual(self.game.state.minions[1].dispatch.planet, PLANETS[5])
        self.assertEqual(self.game.state.minions[1].loadout, {})
        self.assertEqual(len(planet_missions(self.game.state, PLANETS[5])), 1)

    def test_escape_closes_selection_before_navigation(self):
        self.click(DISPATCH_BUTTON)
        event = SimpleNamespace(type=sdl2.SDL_KEYDOWN, key=sdl2.SDLK_ESCAPE)
        self.panel.handle_event(event)
        self.assertFalse(self.panel.dispatch_open)
        self.assertTrue(self.game.navigation_open)
        self.panel.handle_event(event)
        self.assertFalse(self.game.navigation_open)

    def test_multiple_minions_on_one_planet_have_individual_recall_targets(self):
        for index in range(3):
            for category in ('drill','suit','oxygen'):
                image=f'eq_{category}_advanced'
                self.game.state.add_equipment(image,1)
                item=next(item for item in self.game.state.inventory_items() if item.image==image)
                self.game.state.equip_minion(index,item)
            self.game.state.start_minion_dispatch(index, PLANETS[5])
        self.assertEqual(len(planet_missions(self.game.state, PLANETS[5])), 3)
        self.now = max(minion.dispatch.gathering_at for minion in self.game.state.minions) + 5
        self.click(recall_bounds(1))
        self.assertIsNone(self.game.state.minions[0].dispatch.recalled_at)
        self.assertIsNotNone(self.game.state.minions[1].dispatch.recalled_at)
        self.assertIsNone(self.game.state.minions[2].dispatch.recalled_at)
