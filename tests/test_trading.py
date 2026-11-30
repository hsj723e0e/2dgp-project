import random
import unittest

from game_state import GameState, RECIPES
from orders import Order, SALE_PRICES, create_order


class TradingTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.state = GameState(clock=lambda: self.now, rng=random.Random(4))
        self.state.workbench_slots[0].unlocked = True

    def test_each_equipment_customer_can_sell_and_duplicate_request_is_rejected(self):
        for identifier, customer in enumerate(("npc_novice", "npc_expert", "npc_tourist", "npc_mysterious"), 10):
            order = create_order(identifier, customer, random.Random(identifier))
            self.state.current_order = order
            for equipment, quantity in order.requirements:
                self.state.equipment[equipment] = quantity
            before = self.state.coins
            value = self.state.sale_value(order)
            self.assertTrue(self.state.sell_order(identifier)[0])
            self.assertEqual(self.state.coins, before + value)
            for equipment, _ in order.requirements:
                self.assertEqual(self.state.equipment[equipment], 0)
            self.assertFalse(self.state.sell_order(identifier)[0])
            self.assertEqual(self.state.coins, before + value)

    def test_missing_one_item_prevents_partial_sale(self):
        order = Order(20, "npc_tourist", (("eq_drill_01", 2), ("eq_suit_02", 2)))
        self.state.current_order = order
        self.state.equipment["eq_drill_01"] = 2
        self.state.equipment["eq_suit_02"] = 1
        inventory = self.state.equipment.copy()
        self.assertFalse(self.state.sell_order(20)[0])
        self.assertEqual(self.state.equipment, inventory)
        self.assertEqual(self.state.coins, 100)
        self.assertIs(self.state.current_order, order)

    def test_completed_order_cannot_process_the_next_customer(self):
        old = self.state.current_order
        self.state.decline_order(old.identifier)
        self.now = 8
        self.state.update_customers()
        current = self.state.current_order
        self.assertFalse(self.state.sell_order(old.identifier)[0])
        self.assertIs(self.state.current_order, current)

    def test_base_sale_prices_stay_fixed_as_time_passes(self):
        for image, price in SALE_PRICES.items():
            order = Order(1, "npc_novice", ((image, 2),))
            for at in (0, 59, 60, 120, 480, 1199):
                self.now = at
                self.assertEqual(self.state.sale_value(order), price * 2)
        self.now = 120
        self.state.purchase("mat_01", 1)
        self.assertEqual(self.state.coins, 92)

    def test_new_session_can_buy_craft_collect_and_sell_first_order(self):
        order = self.state.current_order
        for equipment, quantity in order.requirements:
            recipe = RECIPES[equipment]
            for material, needed in recipe.ingredients.items():
                self.assertTrue(self.state.purchase(material, needed * quantity)[0])
            for _ in range(quantity):
                self.assertTrue(self.state.start_craft(equipment)[0])
                self.now += recipe.seconds
                self.assertTrue(self.state.collect()[0])
        coins = self.state.coins
        value = self.state.sale_value(order)
        self.assertTrue(self.state.sell_order(order.identifier)[0])
        self.assertEqual(self.state.coins, coins + value)
        self.assertGreater(self.state.coins, 100)
        self.assertEqual(sum(self.state.equipment.values()), 0)


if __name__ == "__main__":
    unittest.main()
