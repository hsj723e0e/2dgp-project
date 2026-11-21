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
        self.assertEqual(self.state.inventory_items(), before)
        self.assertTrue(self.state.equip_minion(1, item)[0])

    def test_storage_removes_assignment_and_new_session_resets_ownership(self):
        self.state.buy_minion(0)
        item = self.state.inventory_items()[0]
        self.state.equip_minion(0, item)
        self.state.store_equipment(item.image, item.unit_id)
        self.assertEqual(self.state.minions[0].loadout, {})
        self.state.withdraw_equipment(item.image, item.unit_id)
        self.assertEqual(self.state.minions[0].equipped_items(self.state), {})
        self.assertFalse(GameState().minions[0].owned)

    def test_personal_equipment_level_and_session_lock(self):
        self.state.buy_minion(0)
        self.state.personal_equipment['eq_suit_03'] = 6
        item = self.state.inventory_items()[-1]
        self.assertTrue(self.state.equip_minion(0, item)[0])
        self.assertEqual(self.state.minions[0].equipped_items(self.state)['suit'].level, 6)
        self.now = 1200
        self.assertFalse(self.state.unequip_minion(0, 'suit')[0])
        self.assertFalse(self.state.equip_minion(0, self.state.inventory_items()[0])[0])
