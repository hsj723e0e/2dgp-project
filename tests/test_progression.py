import random
import unittest

from game_state import GameState, PERSONAL_IDS, PERSONAL_CORE_COST, personal_upgrade_cost, rental_success_probability
from orders import Order, RENTAL_DURATIONS


class EquipmentUnitTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.state = GameState(clock=lambda: self.now, rng=random.Random(1))
        self.state.workbench_slots[0].unlocked = True

    def test_count_only_inventory_and_specific_unit_sale(self):
        self.state.equipment["eq_drill_01"] = 2
        first, second = self.state.available_units("eq_drill_01")
        self.assertNotEqual(first.identifier, second.identifier)
        second.level = 3
        self.state.current_order = Order(30, "npc_novice", (("eq_drill_01", 1),))
        self.assertTrue(self.state.sell_order(30, (first.identifier,))[0])
        self.assertEqual(self.state.available_units("eq_drill_01"), (second,))
        self.assertEqual(second.level, 3)

    def test_rental_returns_the_same_unit_and_level(self):
        self.state.equipment["eq_drill_01"] = 1
        unit = self.state.available_units("eq_drill_01")[0]
        unit.level = 4
        self.state.current_order = Order(31, "npc_novice", (("eq_drill_01", 1),))
        self.assertTrue(self.state.start_rental(31, (unit.identifier,))[0])
        self.state.rng.random = lambda: 0
        self.now = RENTAL_DURATIONS["npc_novice"]
        self.state.update_rentals()
        self.assertIs(self.state.available_units("eq_drill_01")[0], unit)
        self.assertEqual(unit.level, 4)

    def test_duplicate_or_wrong_unit_selection_keeps_inventory(self):
        self.state.equipment["eq_drill_01"] = 2
        unit = self.state.available_units("eq_drill_01")[0]
        self.state.current_order = Order(32, "npc_novice", (("eq_drill_01", 2),))
        for identifiers in ((unit.identifier, unit.identifier), (9999, 9998)):
            self.assertFalse(self.state.sell_order(32, identifiers)[0])
            self.assertEqual(self.state.equipment["eq_drill_01"], 2)
            self.assertEqual(self.state.coins, 100)

    def test_upgrade_charges_coins_and_changes_only_selected_unit(self):
        self.state.equipment["eq_drill_01"] = 2
        first, second = self.state.available_units("eq_drill_01")
        self.assertTrue(self.state.enhance_basic("eq_drill_01", second.identifier)[0])
        self.assertEqual(self.state.coins, 88)
        self.assertEqual((first.level, second.level), (0, 1))
        self.assertTrue(self.state.enhance_basic("eq_drill_01", second.identifier)[0])
        self.assertEqual(self.state.coins, 68)
        self.assertEqual(second.level, 2)

    def test_upgrade_rejects_missing_unit_low_funds_and_max_level(self):
        self.state.equipment["eq_drill_01"] = 1
        unit = self.state.available_units("eq_drill_01")[0]
        self.state.coins = 0
        self.assertFalse(self.state.enhance_basic("eq_drill_01", unit.identifier)[0])
        self.assertEqual(unit.level, 0)
        self.state.coins = 999
        unit.level = 5
        self.assertFalse(self.state.enhance_basic("eq_drill_01", unit.identifier)[0])
        self.assertFalse(self.state.enhance_basic("eq_drill_01", 9999)[0])
        self.assertEqual(self.state.coins, 999)

    def test_rental_uses_selected_average_level_and_freezes_probability(self):
        self.state.equipment["eq_drill_01"] = 2
        first, second = self.state.available_units("eq_drill_01")
        second.level = 4
        self.state.current_order = Order(41, "npc_novice", (("eq_drill_01", 2),))
        self.assertTrue(self.state.start_rental(41, (first.identifier, second.identifier))[0])
        contract = self.state.rentals[-1]
        self.assertAlmostEqual(contract.success_probability, .94)
        second.level = 5
        self.assertAlmostEqual(contract.success_probability, .94)
        self.assertAlmostEqual(rental_success_probability((second,)), .98)


class PersonalEquipmentTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.state = GameState(clock=lambda: self.now)

    def supply(self, equipment):
        for image in self.state.personal_recipe(equipment):
            self.assertTrue(self.state.add_equipment(image, 1))

    def complete(self, equipment):
        self.supply(equipment)
        self.assertTrue(self.state.craft_personal(equipment)[0])
        self.assertIsNone(self.state.personal_equipment[equipment])
        self.now += 20
        self.state.update_crafting()
        self.assertEqual(self.state.personal_equipment[equipment], 0)

    def test_each_personal_type_consumes_three_tiers_and_six_cores(self):
        self.state.rewards['item_core'] = 18
        for equipment in PERSONAL_IDS:
            self.complete(equipment)
            self.assertNotIn(equipment, self.state.equipment)
        self.assertEqual(self.state.rewards['item_core'], 0)
        self.assertEqual(sum(self.state.equipment.values()), 0)

    def test_missing_cores_duplicate_and_unknown_personal_craft_are_atomic(self):
        state = self.state
        self.supply(PERSONAL_IDS[0])
        state.rewards['item_core'] = 5
        self.assertFalse(state.craft_personal(PERSONAL_IDS[0])[0])
        self.assertEqual(sum(state.equipment.values()), 3)
        self.assertEqual(state.rewards['item_core'], 5)
        state.rewards['item_core'] = 12
        self.assertTrue(state.craft_personal(PERSONAL_IDS[0])[0])
        self.assertFalse(state.craft_personal(PERSONAL_IDS[0])[0])
        self.assertFalse(state.craft_personal('eq_drill_01')[0])
        self.assertEqual(state.rewards['item_core'], 6)

    def test_personal_upgrade_uses_increasing_chips_and_stops_at_five(self):
        state = self.state
        state.rewards['item_core'] = 6
        state.coins = 10000
        state.rewards['item_chip'] = sum(personal_upgrade_cost(level) for level in range(5))
        equipment = PERSONAL_IDS[0]
        self.complete(equipment)
        for level in range(1,6):
            self.assertTrue(state.enhance_personal(equipment)[0])
            self.assertEqual(state.personal_equipment[equipment], level)
        self.assertEqual(state.personal_performance(equipment), 163)
        self.assertEqual(state.rewards['item_chip'], 0)
        state.rewards['item_chip'] = 3
        self.assertFalse(state.enhance_personal(equipment)[0])
        self.assertEqual(state.rewards['item_chip'], 3)

    def test_personal_upgrade_cannot_use_coins_or_unowned_equipment(self):
        self.state.coins = 999
        self.assertFalse(self.state.enhance_personal(PERSONAL_IDS[0])[0])
        self.state.rewards['item_core'] = 6
        self.complete(PERSONAL_IDS[0])
        self.assertFalse(self.state.enhance_personal(PERSONAL_IDS[0])[0])
        self.assertEqual(self.state.coins, 999)

    def test_personal_equipment_cannot_be_sold_or_rented(self):
        self.state.personal_equipment[PERSONAL_IDS[0]] = 4
        self.state.current_order = Order(91,'npc_novice',((PERSONAL_IDS[0],1),))
        self.assertFalse(self.state.sell_order(91)[0])
        self.assertFalse(self.state.start_rental(91)[0])
        self.assertEqual(self.state.personal_equipment[PERSONAL_IDS[0]], 4)


class FullProgressionTests(unittest.TestCase):
    def test_starting_coins_to_sales_core_rentals_and_personal_upgrade(self):
        now = [0.0]
        state = GameState(clock=lambda: now[0], rng=random.Random(5))
        state.workbench_slots[0].unlocked = True
        state.rng.random = lambda: 0

        def craft(equipment):
            from game_state import RECIPES
            recipe = RECIPES[equipment]
            for material, quantity in recipe.ingredients.items():
                needed = max(0, quantity - state.materials[material])
                if needed:
                    self.assertTrue(state.purchase(material, needed)[0])
            self.assertTrue(state.start_craft(equipment)[0])
            now[0] += recipe.seconds
            self.assertTrue(state.collect()[0])

        craft("eq_drill_01")
        state.current_order = Order(100, "npc_novice", (("eq_drill_01", 1),))
        self.assertTrue(state.sell_order(100)[0])
        craft("eq_drill_02")
        craft("eq_drill_02")
        medium = state.available_units("eq_drill_02")
        self.assertTrue(state.enhance_basic("eq_drill_02", medium[0].identifier)[0])
        for identifier in range(101, 104):
            state.current_order = Order(identifier, "npc_expert", (("eq_drill_02", 2),))
            self.assertTrue(state.start_rental(identifier, tuple(unit.identifier for unit in medium))[0])
            self.assertAlmostEqual(state.rentals[-1].success_probability, .91)
            now[0] += RENTAL_DURATIONS["npc_expert"]
            state.update_rentals()
        self.assertEqual(state.rewards["item_core"], PERSONAL_CORE_COST)
        craft("eq_drill_01")
        state.current_order = Order(199, 'npc_novice', (('eq_drill_01', 1),))
        self.assertTrue(state.sell_order(199)[0])
        craft("eq_drill_01")
        self.assertTrue(state.add_equipment("eq_drill_advanced",1))
        self.assertTrue(state.craft_personal(PERSONAL_IDS[0])[0])
        now[0] += 20
        state.update_crafting()
        craft("eq_drill_01")
        for identifier in range(104, 107):
            state.current_order = Order(identifier, "npc_novice", (("eq_drill_01", 1),))
            self.assertTrue(state.start_rental(identifier)[0])
            now[0] += RENTAL_DURATIONS["npc_novice"]
            state.update_rentals()
        state.current_order = Order(200,'npc_expert',(('eq_drill_02',1),))
        self.assertTrue(state.sell_order(200)[0])
        self.assertTrue(state.enhance_personal(PERSONAL_IDS[0])[0])
        self.assertEqual(state.personal_equipment[PERSONAL_IDS[0]], 1)
        self.assertGreater(state.session_remaining, 0)
