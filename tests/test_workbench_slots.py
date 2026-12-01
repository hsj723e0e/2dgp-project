from airlock import Airlock
import unittest

import sdl2

from exploration import Expedition
from game_state import GameState, RECIPES, WORKBENCH_PRICES
from main import Game
from workbench_panel import WorkbenchPanel, UNLOCK_BUTTON, workbench_bounds
from workshop import STATIONS


class WorkbenchSlotTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.state = GameState(clock=lambda: self.now)

    def unlock_all(self):
        self.state.coins = sum(WORKBENCH_PRICES)
        for index in range(4):
            self.assertTrue(self.state.unlock_workbench(index)[0])

    def prepare(self):
        self.unlock_all()
        self.state.materials.update(mat_01=100, mat_02=100, mat_03=100)

    def test_four_slots_start_locked_with_exact_prices_and_charge_once(self):
        self.assertEqual(WORKBENCH_PRICES, (100, 1000, 2000, 5000))
        self.assertEqual(len(self.state.workbench_slots), 4)
        self.assertFalse(any(slot.unlocked for slot in self.state.workbench_slots))
        self.unlock_all()
        self.assertEqual(self.state.coins, 0)
        for index in range(4):
            self.assertFalse(self.state.unlock_workbench(index)[0])
        self.assertEqual(self.state.coins, 0)

    def test_first_slot_can_be_bought_with_starting_coins_and_other_slots_independently(self):
        self.assertTrue(self.state.unlock_workbench(0)[0])
        self.assertEqual(self.state.coins, 0)
        self.state.coins = 5000
        self.assertTrue(self.state.unlock_workbench(3)[0])
        self.assertFalse(self.state.workbench_slots[1].unlocked)
        self.assertFalse(self.state.workbench_slots[2].unlocked)

    def test_locked_crafting_staging_insufficient_funds_and_invalid_indices(self):
        self.state.materials.update(mat_01=20, mat_03=20)
        before = self.state.materials.copy()
        self.assertFalse(self.state.start_craft('eq_drill_01')[0])
        self.assertFalse(self.state.stage_craft_material('eq_drill_01', 'mat_01')[0])
        for index in (-1, 4, True, None, 1):
            self.assertFalse(self.state.unlock_workbench(index)[0])
        self.assertEqual(self.state.materials, before)
        self.assertEqual(self.state.coins, 100)

    def test_four_independent_jobs_collect_without_selecting_them(self):
        self.prepare()
        recipes = ('eq_drill_01', 'eq_suit_01', 'eq_oxygen_01', 'eq_drill_02')
        for index, equipment in enumerate(recipes):
            self.state.select_workbench(index)
            self.assertTrue(self.state.start_craft(equipment)[0])
        self.assertEqual(sum(slot.job is not None for slot in self.state.workbench_slots), 4)
        self.now = 14
        self.assertIsNotNone(self.state.update_crafting())
        self.assertIsNone(self.state.update_crafting())
        self.assertEqual(self.state.selected_workbench, 3)
        self.assertTrue(all(slot.job is None for slot in self.state.workbench_slots))
        self.assertEqual(self.state.collected_equipment_count, 4)
        for equipment in recipes:
            self.assertEqual(self.state.equipment[equipment], 1)

    def test_staging_is_independent_and_shared_stack_reserves_only_one_bag_slot(self):
        self.unlock_all()
        self.state.materials.update(mat_01=4, mat_03=2)
        for index in (0, 1):
            self.state.select_workbench(index)
            self.state.stage_craft_material('eq_drill_01', 'mat_01')
            self.state.stage_craft_material('eq_drill_01', 'mat_03')
        self.assertEqual(self.state.materials['mat_01'], 0)
        self.assertEqual(self.state.reserved_craft_materials, {'mat_01': 4, 'mat_03': 2})
        self.assertEqual(self.state.inventory_used, 2)
        self.state.add_equipment('eq_drill_02', 7)
        self.assertEqual(self.state.inventory_free, 0)
        self.state.select_workbench(2)
        self.assertTrue(self.state.receive_resource('mat_01', 1))
        self.state.clear_all_craft_materials()
        self.assertEqual(self.state.materials['mat_01'], 5)
        self.assertEqual(self.state.materials['mat_03'], 2)
        self.assertEqual(self.state.inventory_used, 9)
        self.assertEqual(self.state.reserved_craft_materials, {})

    def test_completion_of_one_slot_does_not_clear_another_slot_staging(self):
        self.prepare()
        self.state.start_craft('eq_drill_01')
        self.state.select_workbench(1)
        self.state.stage_craft_material('eq_suit_01', 'mat_01')
        before = dict(self.state.staged_materials)
        self.now = 10
        self.state.update_crafting()
        self.assertEqual(self.state.staged_materials, before)
        self.assertIsNone(self.state.workbench_slots[0].job)

    def test_full_bag_preserves_pending_jobs_and_collects_in_completion_order(self):
        self.prepare()
        for index in range(3):
            self.state.select_workbench(index)
            self.state.start_craft('eq_drill_01')
        self.state.add_equipment('eq_suit_02', 5)
        self.assertEqual(self.state.inventory_used, 8)
        self.now = 10
        self.state.select_workbench(2)
        self.assertFalse(self.state.collect()[0])
        self.assertIsNone(self.state.workbench_slots[0].job)
        self.assertIsNotNone(self.state.workbench_slots[1].job)
        self.assertIsNotNone(self.state.workbench_slots[2].job)
        self.assertEqual(self.state.collected_equipment_count, 1)
        unit = self.state.available_units('eq_suit_02')[0]
        self.state.store_equipment(unit.equipment, unit.identifier)
        self.state.update_crafting()
        self.assertIsNone(self.state.workbench_slots[1].job)
        self.assertIsNotNone(self.state.workbench_slots[2].job)
        self.assertEqual(self.state.collected_equipment_count, 2)

    def test_session_end_settles_all_due_jobs_and_refunds_every_slot(self):
        self.prepare()
        self.state.session_end_at = RECIPES['eq_drill_01'].seconds
        self.state.start_craft('eq_drill_01')
        self.state.select_workbench(1)
        self.state.start_craft('eq_suit_01')
        for index in (2, 3):
            self.state.select_workbench(index)
            self.state.stage_craft_material('eq_drill_01', 'mat_01')
        self.now = 100
        result = self.state.finish_session()
        self.assertEqual(result.collected_equipment, 1)
        self.assertEqual(self.state.equipment['eq_drill_01'], 1)
        self.assertEqual(self.state.equipment['eq_suit_01'], 0)
        self.assertEqual(self.state.reserved_craft_materials, {})
        self.assertEqual(self.state.materials['mat_01'], 95)
        self.assertFalse(self.state.unlock_workbench(0)[0])


class WorkbenchSlotUITests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.game = Game.__new__(Game)
        self.game.airlock = Airlock.__new__(Airlock)
        self.game.airlock.game = self.game
        self.game.airlock.reset()
        self.game.state = GameState(clock=lambda: self.now)
        self.game.active_station = STATIONS[0]
        self.game.selected_entry = 0
        self.game.inventory_open = False
        self.game.navigation_open = False
        self.game.selected_minion = None
        self.game.feedback = ''
        self.game.feedback_success = True
        self.game.expedition = Expedition(self.game.state)
        self.game.workbench_panel = WorkbenchPanel(self.game)
        self.panel = self.game.workbench_panel

    def click(self, bounds):
        left, bottom, right, top = bounds
        self.panel.handle_click((left+right)/2, (bottom+top)/2)

    def test_tab_selects_exact_slot_and_unlock_button_charges_its_price(self):
        self.game.state.coins = 8100
        for index, price in enumerate(WORKBENCH_PRICES):
            self.click(workbench_bounds(index))
            self.assertEqual(self.game.state.selected_workbench, index)
            coins = self.game.state.coins
            self.click(UNLOCK_BUTTON)
            self.assertEqual(self.game.state.coins, coins-price)
            self.assertTrue(self.game.state.workbench_slots[index].unlocked)

    def test_tab_keeps_each_slots_recipe_and_pending_materials(self):
        self.game.state.coins = 1100
        self.game.state.unlock_workbench(0)
        self.game.state.unlock_workbench(1)
        self.game.state.materials.update(mat_01=10, mat_03=10)
        self.game.select_entry(1)
        self.panel.load_material('mat_01')
        self.panel.handle_key(sdl2.SDLK_TAB)
        self.assertEqual(self.game.selected_entry, 0)
        self.game.select_entry(2)
        self.panel.load_material('mat_03')
        self.click(workbench_bounds(0))
        self.assertEqual(self.game.selected_entry, 1)
        self.assertEqual(self.game.state.staged_materials, {'mat_01': 3})
        self.click(workbench_bounds(1))
        self.assertEqual(self.game.selected_entry, 2)
        self.assertEqual(self.game.state.staged_materials, {'mat_03': 2})
        self.game.close_panel()
        self.assertEqual(self.game.state.reserved_craft_materials, {})
        self.assertEqual(self.game.state.materials['mat_01'], 10)
        self.assertEqual(self.game.state.materials['mat_03'], 10)

    def test_main_update_does_not_refund_another_workbenchs_materials(self):
        self.game.state.coins = 1100
        self.game.state.unlock_workbench(0)
        self.game.state.unlock_workbench(1)
        self.game.state.materials.update(mat_01=10, mat_03=10)
        self.game.state.start_craft('eq_drill_01')
        self.panel.select_slot(1)
        self.panel.load_material('mat_01')
        before = dict(self.game.state.staged_materials)
        self.now = 10
        self.game.update(0.05)
        self.assertEqual(self.game.state.staged_materials, before)
        self.assertIsNone(self.game.state.workbench_slots[0].job)
