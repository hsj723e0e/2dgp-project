import unittest
from types import SimpleNamespace
from game_state import GameState, PERSONAL_CRAFT_SECONDS, PERSONAL_IDS
from enhancement_panel import EnhancementPanel, MODES
from personal_forge import ingredient_bounds, BAG_ORIGIN
from inventory_panel import slot_bounds


class PersonalForgeTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.state = GameState(clock=lambda: self.now)
        self.state.rewards['item_core'] = 12
        self.equipment = PERSONAL_IDS[0]
        for image in self.state.personal_recipe(self.equipment):
            self.state.add_equipment(image,1)
        self.game = SimpleNamespace(state=self.state,feedback='',feedback_success=True)
        self.panel = EnhancementPanel(self.game)
        self.panel.select_mode('personal')

    def click(self,bounds):
        left,bottom,right,top = bounds
        self.panel.handle_click((left+right)/2,(bottom+top)/2)

    def load(self,index,unit=None):
        self.click(ingredient_bounds(index))
        if index<3:
            image = self.state.personal_recipe(self.equipment)[index]
            unit = unit or self.state.available_units(image)[0]
            slot = next(i for i,item in enumerate(self.state.inventory_items()) if item.unit_id==unit.identifier)
            self.click(slot_bounds(BAG_ORIGIN,slot,3))

    def test_only_two_tabs_and_explicit_inventory_choices_consume_exact_units(self):
        self.assertEqual(MODES,('basic','personal'))
        self.state.add_equipment('eq_drill_01',1)
        first,second = self.state.available_units('eq_drill_01')
        second.level=7
        self.load(0,second)
        self.load(1)
        self.load(2)
        self.load(3)
        self.panel.perform_action()
        self.assertTrue(self.game.feedback_success)
        self.assertEqual(self.state.available_units('eq_drill_01'),(first,))
        self.assertEqual(self.state.rewards['item_core'],6)
        self.assertIsNone(self.state.personal_equipment[self.equipment])
        self.now = PERSONAL_CRAFT_SECONDS - .001
        self.state.update_crafting()
        self.assertIsNone(self.state.personal_equipment[self.equipment])
        self.now = PERSONAL_CRAFT_SECONDS
        self.state.update_crafting()
        self.assertEqual(self.state.personal_equipment[self.equipment],0)
        self.state.update_crafting()
        self.assertEqual(self.state.collected_equipment_count,1)

    def test_missing_staging_and_wrong_or_duplicate_ids_never_consume(self):
        self.panel.perform_action()
        self.assertFalse(self.game.feedback_success)
        ids=tuple(self.state.available_units(image)[0].identifier for image in self.state.personal_recipe(self.equipment))
        for selected in ((ids[0],)*3, ids[:2], (999,*ids[1:])):
            self.assertFalse(self.state.craft_personal(self.equipment,selected)[0])
        self.assertEqual(self.state.rewards['item_core'],12)
        self.assertEqual(sum(self.state.equipment.values()),3)

    def test_stale_selected_unit_does_not_consume_other_equipment(self):
        for index in range(4): self.load(index)
        unit=self.panel.forge.selected_unit(0)
        self.state.store_equipment(unit.equipment,unit.identifier)
        self.panel.perform_action()
        self.assertFalse(self.game.feedback_success)
        self.assertFalse(self.state.personal_jobs)
        self.assertEqual(self.state.rewards['item_core'],12)

    def test_missing_one_tier_or_storage_only_gear_is_insufficient(self):
        unit=self.state.available_units('eq_drill_advanced')[0]
        self.state.store_equipment(unit.equipment,unit.identifier)
        self.assertFalse(self.state.personal_craft_status(self.equipment)[0])
        self.assertEqual(self.state.rewards['item_core'],12)

    def test_switching_recipe_clears_staging_without_consuming(self):
        self.load(0)
        self.load(3)
        self.panel.select_entry(1)
        self.assertFalse(self.panel.forge.units)
        self.assertFalse(self.panel.forge.core_loaded)
        self.assertEqual(sum(self.state.equipment.values()),3)
        self.assertEqual(self.state.rewards['item_core'],12)

    def test_deadline_completes_only_jobs_due_before_session_end(self):
        self.now = self.state.session_end_at - PERSONAL_CRAFT_SECONDS / 2
        self.assertTrue(self.state.craft_personal(self.equipment)[0])
        self.now=self.state.session_end_at+100
        self.state.finish_session()
        self.assertIsNone(self.state.personal_equipment[self.equipment])
        self.state.update_crafting()
        self.assertIsNone(self.state.personal_equipment[self.equipment])
        fresh=GameState(clock=lambda:self.now)
        self.assertFalse(fresh.personal_jobs)

    def test_duplicate_craft_while_running_never_charges_again(self):
        self.assertTrue(self.state.craft_personal(self.equipment)[0])
        self.assertFalse(self.state.craft_personal(self.equipment)[0])
        self.assertEqual(self.state.rewards['item_core'],6)
        self.assertEqual(len(self.state.personal_jobs),1)


if __name__=='__main__': unittest.main()
