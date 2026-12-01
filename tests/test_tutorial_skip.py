import unittest
from types import SimpleNamespace

import sdl2

from exploration import Expedition
from game_state import GameState, SESSION_DURATION
from main import Game
from tutorial import WorkshopTutorial


class TutorialSkipTests(unittest.TestCase):
    def test_f9_completes_tutorial_and_enables_normal_customers(self):
        now = [50.0]
        game = Game.__new__(Game)
        game.state = GameState(clock=lambda: now[0], starter_equipment=True, session_duration=None)
        game.expedition = Expedition(game.state)
        game.tutorial = WorkshopTutorial(game.state)
        starter_units = game.state.inventory_items()
        game.handle_events([SimpleNamespace(type=sdl2.SDL_KEYDOWN, key=sdl2.SDLK_F9)])
        self.assertIsNone(game.tutorial)
        self.assertTrue(game.state.workbench_slots[0].unlocked)
        self.assertEqual(game.state.coins, 0)
        self.assertEqual(game.state.inventory_items(), starter_units)
        self.assertEqual(game.state.session_remaining, SESSION_DURATION)
        game.state.update_customers()
        self.assertIsNotNone(game.state.current_order)

    def test_skipping_keeps_started_jobs_and_already_paid_unlock(self):
        now = [60.0]
        game = Game.__new__(Game)
        game.state = GameState(clock=lambda: now[0], session_duration=None)
        game.expedition = Expedition(game.state)
        game.tutorial = WorkshopTutorial(game.state)
        game.state.coins = 140
        self.assertTrue(game.state.unlock_workbench(0)[0])
        game.state.materials.update(mat_01=2, mat_03=1)
        self.assertTrue(game.state.start_craft("eq_drill_01")[0])
        job = game.state.job
        game.handle_events([SimpleNamespace(type=sdl2.SDL_KEYDOWN, key=sdl2.SDLK_F9)])
        self.assertIs(game.state.job, job)
        self.assertEqual(game.state.coins, 40)
        now[0] = job.ready_at
        self.assertEqual(game.state.update_crafting(), "eq_drill_01")
