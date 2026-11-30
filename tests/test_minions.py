import unittest

from game_state import GameState, InventoryItem
from minions import MINION_PRICES


class MinionTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.state = GameState(clock=lambda: self.now, starter_equipment=True)
        self.state.coins = 16000

    def test_three_prices_purchase_once_and_exact_balance(self):
        self.assertEqual(tuple(minion.price for minion in self.state.minions), MINION_PRICES)
        for index in range(3):
            self.assertTrue(self.state.buy_minion(index)[0])
            balance = self.state.coins
            self.assertFalse(self.state.buy_minion(index)[0])
            self.assertEqual(self.state.coins, balance)
        self.assertEqual(self.state.coins, 0)

    def test_invalid_unaffordable_and_expired_purchase_are_atomic(self):
        self.state.coins = 999
        for index in (-1, 3, True, None, 0):
            self.assertFalse(self.state.buy_minion(index)[0])
        self.assertEqual(self.state.coins, 999)
        self.state.coins = 1000
        self.now = 1200
        self.assertFalse(self.state.buy_minion(0)[0])
        self.assertFalse(self.state.minions[0].owned)

    def test_equipment_requires_owned_minion_and_real_equipment(self):
        item = self.state.inventory_items()[0]
        self.assertFalse(self.state.equip_minion(0, item)[0])
        self.state.buy_minion(0)
        for invalid in (InventoryItem('mat_01'), InventoryItem('eq_drill_01', unit_id=999)):
            self.assertFalse(self.state.equip_minion(0, invalid)[0])
        self.assertTrue(self.state.equip_minion(0, item)[0])
        self.assertEqual(self.state.minions[0].equipped_items(self.state)['drill'], item)
        self.assertTrue(self.state.unequip_minion(0, 'drill')[0])
        self.assertFalse(self.state.unequip_minion(0, 'drill')[0])

    def test_same_unit_cannot_be_shared_and_swapping_preserves_inventory(self):
        self.state.buy_minion(0)
        self.state.buy_minion(1)
        item = self.state.inventory_items()[0]
        self.state.equip_minion(0, item)
        self.assertFalse(self.state.equip_minion(1, item)[0])
        self.state.add_equipment('eq_drill_02', 1)
        replacement = self.state.inventory_items()[-1]
        before = self.state.inventory_items()
        self.assertTrue(self.state.equip_minion(0, replacement)[0])
        self.assertNotIn(replacement, self.state.inventory_items())
        self.assertIn(item, self.state.inventory_items())
        self.assertEqual(len(self.state.inventory_items()), len(before))
        self.assertTrue(self.state.equip_minion(1, item)[0])

    def test_equipped_unit_is_removed_from_bag_and_cannot_be_stored(self):
        self.state.buy_minion(0)
        item = self.state.inventory_items()[0]
        self.state.equip_minion(0, item)
        self.assertNotIn(item, self.state.inventory_items())
        self.assertEqual(self.state.inventory_used, 2)
        self.assertFalse(self.state.store_equipment(item.image, item.unit_id)[0])
        self.assertEqual(self.state.minions[0].equipped_items(self.state)['drill'], item)
        self.state.unequip_minion(0, 'drill')
        self.assertIn(item, self.state.inventory_items())
        self.assertEqual(self.state.inventory_used, 3)
        self.assertTrue(self.state.store_equipment(item.image, item.unit_id)[0])
        self.assertFalse(GameState().minions[0].owned)

    def test_full_bag_blocks_unequip_but_allows_swap_without_loss(self):
        self.state.buy_minion(0)
        item = self.state.inventory_items()[0]
        self.state.equip_minion(0, item)
        self.assertTrue(self.state.add_equipment('eq_drill_02', 7))
        self.assertEqual(self.state.inventory_free, 0)
        before = self.state.inventory_items()
        self.assertFalse(self.state.unequip_minion(0, 'drill')[0])
        self.assertEqual(self.state.inventory_items(), before)
        self.assertEqual(self.state.minions[0].equipped_items(self.state)['drill'], item)
        replacement = before[-1]
        self.assertTrue(self.state.equip_minion(0, replacement)[0])
        self.assertIn(item, self.state.inventory_items())
        self.assertNotIn(replacement, self.state.inventory_items())
        self.assertEqual(self.state.inventory_used, 9)
        self.assertEqual(self.state.minions[0].equipped_items(self.state)['drill'], replacement)

    def test_basic_unit_keeps_identifier_and_level_on_return(self):
        self.state.buy_minion(0)
        unit = self.state.available_units('eq_drill_01')[0]
        unit.level = 8
        item = self.state.inventory_items()[0]
        self.state.equip_minion(0, item)
        self.state.unequip_minion(0, 'drill')
        self.assertEqual(self.state.available_units('eq_drill_01')[0], unit)
        self.assertEqual(self.state.inventory_items().count(item), 1)

    def test_personal_transfer_preserves_ownership_upgrade_and_result(self):
        self.state.buy_minion(0)
        self.state.coins = 1000
        self.state.personal_equipment['eq_suit_03'] = 3
        item = self.state.inventory_items()[-1]
        before = self.state.inventory_used
        self.state.equip_minion(0, item)
        self.assertEqual(self.state.inventory_used, before - 1)
        self.assertNotIn(item, self.state.inventory_items())
        self.assertFalse(self.state.personal_craft_status(item.image)[0])
        self.state.rewards['item_chip'] = 8
        self.assertTrue(self.state.enhance_personal(item.image)[0])
        self.assertEqual(self.state.minions[0].equipped_items(self.state)['suit'].level, 4)
        self.assertTrue(self.state.unequip_minion(0, 'suit')[0])
        returned = next(item for item in self.state.inventory_items() if item.image == 'eq_suit_03')
        self.assertEqual(returned.level, 4)
        self.state.equip_minion(0, returned)
        self.now = 1200
        self.assertEqual(dict(self.state.finish_session().personal_levels)['eq_suit_03'], 4)

    def test_personal_full_bag_and_basic_personal_swaps(self):
        self.state.buy_minion(0)
        self.state.personal_equipment['eq_drill_03'] = 4
        personal = self.state.inventory_items()[-1]
        basic = self.state.inventory_items()[0]
        self.state.equip_minion(0, basic)
        self.state.add_equipment('eq_drill_02', 6)
        self.assertEqual(self.state.inventory_used, 9)
        self.assertTrue(self.state.equip_minion(0, personal)[0])
        self.assertEqual(self.state.inventory_used, 9)
        self.assertIn(basic, self.state.inventory_items())
        self.assertFalse(self.state.unequip_minion(0, 'drill')[0])
        self.assertTrue(self.state.equip_minion(0, basic)[0])
        self.assertEqual(self.state.inventory_used, 9)
        self.assertIn(personal, self.state.inventory_items())

    def test_personal_equipment_level_and_session_lock(self):
        self.state.buy_minion(0)
        self.state.personal_equipment['eq_suit_03'] = 6
        item = self.state.inventory_items()[-1]
        self.assertTrue(self.state.equip_minion(0, item)[0])
        self.assertEqual(self.state.minions[0].equipped_items(self.state)['suit'].level, 6)
        self.now = 1200
        self.assertFalse(self.state.unequip_minion(0, 'suit')[0])
        self.assertFalse(self.state.equip_minion(0, self.state.inventory_items()[0])[0])
