import unittest
from unittest.mock import Mock
from game_state import GameState
from exploration import PLANETS
from gear_balance import RECOMMENDED
from minions import plan_dispatch


class MinionSurvivalTests(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.state=GameState(clock=lambda:self.now)
        self.state.minions[0].owned=True
        self.state.rng.random=Mock(return_value=0)

    def equip(self,tier,level,index=0):
        suffix={1:'01',2:'02',3:'advanced',4:'03'}[tier]
        for category in ('drill','suit','oxygen'):
            image=f'eq_{category}_{suffix}'
            if tier==4: self.state.personal_equipment[image]=level
            else:
                self.state.add_equipment(image,1)
                self.state.available_units(image)[0].level=level
            item=next(item for item in self.state.inventory_items() if item.image==image)
            self.assertTrue(self.state.equip_minion(index,item)[0])

    def send(self,key):
        planet=next(p for p in PLANETS if p.image==key)
        self.assertTrue(self.state.start_minion_dispatch(0,planet)[0])
        return self.state.minions[0].dispatch

    def test_basic_zero_cannot_farm_sun_even_after_a_large_clock_jump(self):
        self.equip(1,0)
        before=self.state.minions[0].equipped_items(self.state)
        mission=self.send('sun')
        self.assertIsNotNone(mission.forced_return_at)
        self.assertLess(mission.return_at-mission.gathering_at,3)
        self.assertEqual(sum(mission.loot().values()),0)
        self.now=mission.home_at+500
        for _ in range(3):self.state.update_minion_dispatches()
        self.assertIsNone(self.state.minions[0].dispatch)
        self.assertIs(self.state.minions[0].last_dispatch,mission)
        self.assertEqual(self.state.minions[0].equipped_items(self.state),before)
        self.assertTrue(self.state.minions[0].owned)
        self.assertFalse(any(self.state.resource_storage.values()))
        self.state.rng.random.assert_not_called()

    def test_recommended_personal_plus_three_completes_sun_and_receives_bonus_once(self):
        self.equip(4,3)
        mission=self.send('sun')
        self.assertIsNone(mission.forced_return_at)
        self.now=mission.storage_at
        for _ in range(3):self.state.update_minion_dispatches()
        self.assertTrue(all(self.state.resource_storage[resource]==mission.quantity for resource in mission.planet.resources))
        self.assertEqual(self.state.resource_storage['item_core'],1)
        self.state.rng.random.assert_called_once()

    def test_undergeared_venus_returns_partial_common_loot_without_losing_units(self):
        self.equip(1,0)
        before=self.state.minions[0].equipped_items(self.state)
        mission=self.send('venus')
        expected=int(mission.quantity*mission.progress(mission.return_at)+1e-9)
        self.assertGreater(expected,0)
        self.assertLess(expected,mission.quantity)
        self.now=mission.home_at
        self.state.update_minion_dispatches()
        self.assertEqual(self.state.minions[0].equipped_items(self.state),before)
        self.assertTrue(all(self.state.resource_storage[resource]==expected for resource in mission.planet.resources))

    def test_each_missing_equipment_category_prevents_unearned_harvest(self):
        for missing in ('drill','suit','oxygen'):
            with self.subTest(missing=missing):
                self.setUp();self.equip(4,3)
                del self.state.minions[0].loadout[missing]
                plan=plan_dispatch(self.state.minions[0].equipped_items(self.state),PLANETS[8])
                self.assertTrue(plan.early)
                self.assertIn(missing,plan.weak_categories)
                self.assertEqual(plan.expected_quantity,0)

    def test_recommended_thresholds_and_tier_equivalence_for_all_planets(self):
        from game_state import InventoryItem
        for key,(tier,level) in RECOMMENDED.items():
            planet=next(p for p in PLANETS if p.image==key)
            def items(t,l):
                suffix={1:'01',2:'02',3:'advanced',4:'03'}[t]
                return {category:InventoryItem(f'eq_{category}_{suffix}',level=l,unit_id=1)
                        for category in ('drill','suit','oxygen')}
            plan=plan_dispatch(items(tier,level),planet)
            self.assertFalse(plan.early)
            self.assertEqual(plan.expected_quantity,plan.quantity)
            for lower in range(1,4):
                self.assertEqual(plan_dispatch(items(lower,3),planet),plan_dispatch(items(lower+1,0),planet))
                self.assertGreaterEqual(plan_dispatch(items(lower,4),planet).expected_quantity,
                                        plan_dispatch(items(lower+1,0),planet).expected_quantity)

    def test_manual_recall_can_preempt_automatic_retreat_without_rare_reward(self):
        self.equip(2,0)
        mission=self.send('jupiter')
        self.now=mission.gathering_at+mission.gather_seconds*.2
        self.assertLess(self.now,mission.forced_return_at)
        self.assertTrue(self.state.recall_minion(0)[0])
        self.assertEqual(mission.outcome_reason,'직접 귀환')
        self.now=mission.home_at
        self.state.update_minion_dispatches()
        self.assertTrue(all(self.state.resource_storage[resource]==int(mission.quantity*.2) for resource in mission.planet.resources))
        self.state.rng.random.assert_not_called()

    def test_snapshot_does_not_become_a_full_trip_after_midflight_upgrade(self):
        self.equip(4,0)
        mission=self.send('sun')
        forced=mission.forced_return_at
        self.state.personal_equipment.update(eq_drill_03=3,eq_suit_03=3,eq_oxygen_03=3)
        self.assertEqual(mission.forced_return_at,forced)
        self.assertLess(mission.progress(mission.return_at),1)
        self.now=mission.home_at
        self.state.update_minion_dispatches()
        self.state.rng.random.assert_not_called()

    def test_no_payment_for_retreat_delivering_after_session_deadline(self):
        self.equip(1,0)
        self.now=self.state.session_end_at-5
        mission=self.send('sun')
        self.now=mission.home_at+100
        self.state.finish_session()
        self.assertFalse(mission.delivered)
        self.assertFalse(any(self.state.resource_storage.values()))
        self.state.rng.random.assert_not_called()


if __name__=='__main__':unittest.main()
