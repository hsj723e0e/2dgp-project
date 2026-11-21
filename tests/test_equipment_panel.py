import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from exploration import Expedition, GEAR_CATEGORIES
from exploration_panel import FlightPanel
from game_state import GameState
from inventory_panel import BAG_ORIGIN, CLOSE_BAG, EQUIPMENT_ORIGIN, InventoryPanel, slot_bounds


class EquipmentPanelTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        state = GameState(clock=lambda: self.now, starter_equipment=True)
        self.game = SimpleNamespace(state=state, expedition=Expedition(state),
                                    feedback='', feedback_success=True, close_panel=Mock())
        self.panel = InventoryPanel(self.game)

    def click_slot(self, origin, index, columns):
        left, bottom, right, top = slot_bounds(origin, index, columns)
        self.panel.handle_click((left + right) / 2, (bottom + top) / 2)

    def equip_starter_set(self):
        for index in range(3):
            self.click_slot(BAG_ORIGIN, index, 3)

    def test_bag_click_equips_and_slot_click_unequips(self):
        self.equip_starter_set()
        self.assertEqual(set(self.game.expedition.equipped_items()), set(GEAR_CATEGORIES))
        self.assertTrue(self.game.expedition.launch_status()[0])
        self.click_slot(EQUIPMENT_ORIGIN, 1, 1)
        self.assertNotIn('suit', self.game.expedition.equipped_items())
        self.assertFalse(self.game.expedition.launch_status()[0])
        self.assertEqual(self.game.state.inventory_used, 3)

    def test_better_and_personal_gear_replace_same_category(self):
        self.equip_starter_set()
        self.game.state.add_equipment('eq_drill_02', 1)
        self.click_slot(BAG_ORIGIN, 3, 3)
        self.assertEqual(self.game.expedition.equipped_items()['drill'].image, 'eq_drill_02')
        self.game.state.personal_equipment['eq_drill_03'] = 7
        items = self.game.state.inventory_items()
        index = next(index for index, item in enumerate(items) if item.image == 'eq_drill_03')
        self.click_slot(BAG_ORIGIN, index, 3)
        self.assertEqual(self.game.expedition.equipped_items()['drill'].level, 7)
        self.assertEqual(len(self.game.expedition.loadout), 3)

    def test_material_cannot_replace_equipment(self):
        self.equip_starter_set()
        previous = dict(self.game.expedition.loadout)
        self.game.state.receive_resource('mat_01', 1)
        self.click_slot(BAG_ORIGIN, 0, 3)
        self.assertEqual(self.game.expedition.loadout, previous)
        self.assertFalse(self.game.feedback_success)

    def test_flight_and_surface_lock_equipment_but_allow_closing(self):
        self.equip_starter_set()
        previous = dict(self.game.expedition.loadout)
        self.game.expedition.launch()
        self.click_slot(EQUIPMENT_ORIGIN, 0, 1)
        self.assertFalse(self.game.expedition.unequip_gear('drill'))
        self.assertEqual(self.game.expedition.loadout, previous)
        self.game.expedition.arrival_at = None
        self.game.expedition.outside = True
        self.click_slot(EQUIPMENT_ORIGIN, 0, 1)
        self.assertEqual(self.game.expedition.loadout, previous)
        left, bottom, right, top = CLOSE_BAG
        self.panel.handle_click((left + right) / 2, (bottom + top) / 2)
        self.game.close_panel.assert_called_once()

    def test_navigation_no_longer_selects_bag_equipment(self):
        FlightPanel(self.game).handle_click(830, 450)
        self.assertEqual(self.game.expedition.loadout, {})

    def test_stored_equipment_does_not_count_as_worn(self):
        self.equip_starter_set()
        unit = self.game.state.available_units('eq_drill_01')[0]
        self.game.state.store_equipment(unit.equipment, unit.identifier)
        self.assertNotIn('drill', self.game.expedition.equipped_items())
        self.assertFalse(self.game.expedition.launch_status()[0])
