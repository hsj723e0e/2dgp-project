import json
from pathlib import Path
import struct
import unittest
from unittest.mock import Mock

from exploration import Alien, Expedition, GAS_POSITIONS, PLANETS
from game_state import GameState
from player import Player
from surface_assets import SpriteAtlas

ASSETS = Path(__file__).resolve().parents[1] / 'asset'


class SurfaceSystemTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.state = GameState(clock=lambda: self.now, starter_equipment=True)
        self.expedition = Expedition(self.state)
        self.player = Player()
        for item in self.state.inventory_items():
            self.expedition.choose_gear(item)
        self.expedition.planet = PLANETS[2]
        self.expedition.leave_ship(self.player)
        self.expedition.aliens = []

    def test_all_planets_spawn_five_units_in_each_ore(self):
        for planet in PLANETS:
            self.expedition.outside = False
            self.expedition.destination = planet
            self.assertTrue(self.expedition.launch()[0])
            self.now += planet.flight_seconds
            self.expedition.update_flight()
            self.assertTrue(self.expedition.leave_ship(self.player)[0])
            self.assertTrue(all(node.remaining == 5 for node in self.expedition.nodes))
            self.assertEqual({node.resource for node in self.expedition.nodes}, set(planet.resources))

    def test_depletion_stages_and_exactly_five_harvests(self):
        node = self.expedition.nodes[0]
        self.player.x, self.player.y = node.x, node.y - 65
        self.assertEqual(node.sprite_stage, 0)
        for remaining, stage in ((4, 0), (3, 1), (2, 1), (1, 2), (0, 2)):
            self.expedition.update_surface(self.player, 1.65, mining=True)
            self.assertEqual(node.remaining, remaining)
            self.assertEqual(node.sprite_stage, stage)
        self.expedition.update_surface(self.player, 4, mining=True)
        self.assertEqual(self.state.materials[node.resource], 5)
        self.assertEqual(node.remaining, 0)
        self.assertIsNone(self.expedition.mining_node)
        self.assertNotIn(node, [node for node in self.expedition.nodes if node.remaining > 0])

    def test_mining_particles_follow_successful_resource_receipt(self):
        node = self.expedition.nodes[0]
        self.player.x, self.player.y = node.x, node.y - 65
        self.expedition.update_surface(self.player, 1.7, mining=True)
        self.assertTrue(any(effect.name == 'dirt-explosion' for effect in self.expedition.effects))
        self.expedition.update_surface(self.player, 1.4)
        self.assertEqual(self.expedition.effects, [])

    def test_monster_walks_then_winds_up_before_single_hit(self):
        self.player.x, self.player.y = 400, 300
        alien = Alien(550, 300, alert_until=20)
        self.expedition.aliens = [alien]
        self.expedition.update_surface(self.player, 0.4)
        self.assertTrue(alien.moving)
        self.assertLess(alien.x, 550)
        self.assertGreater(alien.walk_time, 0)
        alien.x = 435
        self.expedition.update_surface(self.player, 0.05)
        self.assertIsNotNone(alien.attack_started_at)
        self.assertFalse(alien.moving)
        self.assertEqual(alien.animation_frame(self.expedition.surface_time), 4)
        self.expedition.update_surface(self.player, 0.25)
        self.assertEqual(self.expedition.health, 100)
        self.expedition.update_surface(self.player, 0.15)
        self.assertEqual(self.expedition.health, 90)
        self.assertEqual(alien.animation_frame(self.expedition.surface_time), 6)
        self.assertTrue(any(effect.name == 'claw-swipe' for effect in self.expedition.effects))
        self.expedition.update_surface(self.player, 0.2)
        self.assertEqual(self.expedition.health, 90)

    def test_dodging_a_telegraphed_swipe_avoids_damage(self):
        self.player.x, self.player.y = 400, 300
        self.expedition.aliens = [Alien(435, 300)]
        self.expedition.update_surface(self.player, 0.1)
        self.player.x = 300
        self.expedition.update_surface(self.player, 0.5)
        self.assertEqual(self.expedition.health, 100)
        self.assertTrue(any(effect.name == 'claw-swipe' for effect in self.expedition.effects))

    def test_gas_animation_maps_build_up_to_eruption_and_cooldown(self):
        self.player.x, self.player.y = GAS_POSITIONS[0]
        for time, expected in ((5.9, None), (6, 0), (7, 0.575), (8, 1.15), (9.5, 2.6)):
            self.expedition.surface_time = time
            age = self.expedition.gas_effect_time(0)
            if expected is None:
                self.assertIsNone(age)
            else:
                self.assertAlmostEqual(age, expected)
        self.expedition.surface_time = 7
        self.expedition.update_surface(self.player, 0.5)
        self.assertEqual(self.expedition.health, 100)
        self.expedition.surface_time = 8.1
        self.expedition.update_surface(self.player, 0.3)
        self.assertLess(self.expedition.health, 100)
        health = self.expedition.health
        self.expedition.surface_time = 9.6
        self.expedition.update_surface(self.player, 0.3)
        self.assertEqual(self.expedition.health, health)

    def test_drill_swing_hits_at_contact_once_and_stops(self):
        self.player.x, self.player.y = 400, 300
        alien = Alien(480, 300)
        self.expedition.aliens = [alien]
        self.assertTrue(self.expedition.attack(self.player))
        self.assertTrue(self.expedition.attacking)
        self.assertEqual(alien.health, 60)
        self.expedition.update_surface(self.player, 0.1)
        self.assertEqual(alien.health, 60)
        self.assertFalse(self.expedition.attack(self.player))
        self.expedition.update_surface(self.player, 0.1)
        self.assertEqual(alien.health, 35)
        self.expedition.update_surface(self.player, 0.1)
        self.assertEqual(alien.health, 35)
        self.expedition.update_surface(self.player, 0.15)
        self.assertFalse(self.expedition.attacking)

    def test_monster_outside_swing_range_is_not_hit(self):
        self.player.x, self.player.y = 400, 300
        alien = Alien(480, 300)
        self.expedition.aliens = [alien]
        self.expedition.attack(self.player)
        alien.x = 700
        self.expedition.update_surface(self.player, 0.2)
        self.assertEqual(alien.health, 60)

    def test_empty_swing_uses_facing_and_suspends_mining(self):
        node = self.expedition.nodes[0]
        self.player.x, self.player.y = node.x, node.y - 65
        self.player.facing = 'up'
        self.expedition.update_surface(self.player, 0.2, mining=True)
        progress = node.progress
        self.assertTrue(self.expedition.attack(self.player))
        self.assertIsNone(self.expedition.mining_node)
        self.expedition.update_surface(self.player, 0.3, mining=True)
        self.assertEqual(node.progress, progress)
        self.assertGreater(self.expedition.attack_angle, 1)

    def test_explosion_emits_pixelfx_once_and_preserves_retreat_window(self):
        node = self.expedition.nodes[1]
        self.player.x, self.player.y = node.x, node.y - 65
        self.expedition.update_surface(self.player, 2.1, mining=True)
        self.assertIsNotNone(node.explosion_at)
        self.assertFalse(any(effect.name == 'small-explosion' for effect in self.expedition.effects))
        self.player.x, self.player.y = 285, 320
        self.expedition.update_surface(self.player, 1.6)
        explosions = [effect for effect in self.expedition.effects if effect.name == 'small-explosion']
        self.assertEqual(len(explosions), 1)
        self.assertEqual(node.remaining, 0)
        self.assertEqual(self.expedition.health, 100)
        self.expedition.update_surface(self.player, 0.2)
        self.assertEqual(len([effect for effect in self.expedition.effects if effect.name == 'small-explosion']), 1)


class SpriteAtlasTests(unittest.TestCase):
    def test_all_new_sprite_rectangles_fit_their_png(self):
        names = ['explore_ore_stages', 'explore_alien_actions']
        names += ['pixelfx/' + name for name in ('geyser', 'poison-cloud', 'claw-swipe',
                                                 'hit-spark', 'dirt-explosion', 'small-explosion')]
        for name in names:
            png = (ASSETS / (name + '.png')).read_bytes()
            width, height = struct.unpack('>II', png[16:24])
            frames = json.loads((ASSETS / (name + '.json')).read_text(encoding='utf-8'))['frames']
            for entry in frames:
                rect = entry['frame']
                self.assertGreater(rect['w'], 0)
                self.assertGreater(rect['h'], 0)
                self.assertGreaterEqual(rect['x'], 0)
                self.assertGreaterEqual(rect['y'], 0)
                self.assertLessEqual(rect['x'] + rect['w'], width)
                self.assertLessEqual(rect['y'] + rect['h'], height)
        self.assertTrue((ASSETS / 'pixelfx' / 'LICENSE').is_file())

    def test_pivot_and_vertical_coordinates_and_flip(self):
        atlas = SpriteAtlas.__new__(SpriteAtlas)
        atlas.image = Mock(h=300)
        atlas.frames = [{'frame': {'x': 10, 'y': 20, 'w': 100, 'h': 80}, 'pivot': [30, 60]}]
        atlas.meta = {}
        atlas.draw_frame(0, 400, 200, 2)
        atlas.image.clip_composite_draw.assert_called_with(10, 200, 100, 80, 0, '', 440, 240, 200, 160)
        atlas.draw_frame(0, 400, 200, 2, True)
        atlas.image.clip_composite_draw.assert_called_with(10, 200, 100, 80, 0, 'h', 360, 240, 200, 160)

    def test_effects_stop_or_loop_using_exported_fps(self):
        atlas = SpriteAtlas.__new__(SpriteAtlas)
        atlas.meta = {'fps': 16, 'loop': False}
        atlas.frames = [None] * 8
        atlas.draw_frame = Mock()
        atlas.draw(-0.1, 0, 0)
        atlas.draw(0.5, 0, 0)
        atlas.draw_frame.assert_not_called()
        atlas.draw(0.25, 10, 20)
        atlas.draw_frame.assert_called_with(4, 10, 20, 1, False)
        atlas.draw(0.625, 10, 20, loop=True)
        atlas.draw_frame.assert_called_with(2, 10, 20, 1, False)
