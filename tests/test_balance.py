"""Economy boundaries and scarce rewards, using the same APIs as gameplay."""
import random
import unittest
from unittest.mock import Mock

from exploration import PLANETS
from game_state import (GameState, EquipmentUnit, RECIPES, MATERIAL_PRICES,
                        PERSONAL_CORE_COST, PERSONAL_IDS, basic_upgrade_cost,
                        personal_upgrade_cost, rental_success_probability)
from orders import ADVANCED_EQUIPMENT, SALE_PRICES, Order


class BalanceTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.state = GameState(clock=lambda: self.now, rng=random.Random(4))
        self.state.rng.random = Mock(return_value=0)

    def test_sale_margins_and_tier_progression(self):
        for equipment, recipe in RECIPES.items():
            with self.subTest(equipment=equipment):
                self.assertTrue(set(recipe.ingredients) <= MATERIAL_PRICES.keys())
                material_value = sum(MATERIAL_PRICES[image]*count for image, count in recipe.ingredients.items())
                self.assertGreater(SALE_PRICES[equipment], material_value)
                self.assertTrue(all(count > 0 for count in recipe.ingredients.values()))
        for category in ('drill', 'suit', 'oxygen'):
            items = [f'eq_{category}_{tier}' for tier in ('01', '02', 'advanced')]
            self.assertEqual(sorted(SALE_PRICES[image] for image in items), [SALE_PRICES[image] for image in items])

    def test_beginner_can_open_workbench_and_finish_any_first_order_without_mining(self):
        for seed in range(30):
            now = [0]
            state = GameState(clock=lambda: now[0], rng=random.Random(seed), starter_equipment=True)
            protected = {item.unit_id for item in state.inventory_items()}
            order = state.current_order
            self.assertTrue(state.unlock_workbench(0)[0])
            for image, count in order.requirements:
                for _ in range(count):
                    for resource, needed in RECIPES[image].ingredients.items():
                        self.assertTrue(state.withdraw_resource(resource, needed)[0])
                    self.assertTrue(state.start_craft(image)[0])
                    now[0] += RECIPES[image].seconds
                    self.assertEqual(state.update_crafting(), image)
            selected = tuple(u.identifier for image, count in order.requirements
                             for u in state.available_units(image) if u.identifier not in protected)
            self.assertTrue(state.sell_order(order.identifier, selected)[0])
            self.assertGreater(state.coins, 0)
            self.assertTrue(protected <= {item.unit_id for item in state.inventory_items()})

    def test_customer_demand_grows_after_three_and_eight_minutes(self):
        self.state.rng = random.Random(42)
        for at, pool in ((179, tuple(RECIPES)[:3]), (180, tuple(RECIPES)[:6]), (480, tuple(RECIPES))):
            self.now = at
            seen = set()
            for _ in range(100):
                self.state.current_order = None
                self.state.next_customer_at = at
                self.state.update_customers()
                seen.update(image for image, count in self.state.current_order.requirements)
            self.assertTrue(seen <= set(pool))
            self.assertEqual(seen, set(pool))

    def test_rare_materials_are_bonus_drops_instead_of_ordinary_mining(self):
        for planet in PLANETS:
            self.assertTrue(set(planet.resources) <= MATERIAL_PRICES.keys())
        for planet, resource in ((PLANETS[6], 'item_chip'), (PLANETS[8], 'item_core')):
            self.assertEqual(self.state.try_rare_drop(planet), resource)
            self.assertEqual(self.state.rewards[resource], 1)
            for _ in range(10):
                self.assertIsNone(self.state.try_rare_drop(planet))
            self.assertEqual(self.state.rewards[resource], 1)
        self.assertEqual(self.state.rng.random.call_count, 2)

    def test_chip_cooldown_is_shared_across_planets_and_storage_bonuses(self):
        self.state.try_rare_drop(PLANETS[6])
        self.now = 74.999
        self.assertIsNone(self.state.try_rare_drop(PLANETS[7], to_storage=True))
        self.now = 75
        self.assertEqual(self.state.try_rare_drop(PLANETS[7], to_storage=True), 'item_chip')
        self.assertEqual(self.state.rewards['item_chip'], 1)
        self.assertEqual(self.state.resource_storage['item_chip'], 1)
        self.assertIsNone(self.state.try_rare_drop(PLANETS[6]))

    def test_core_cooldown_and_full_bag_do_not_waste_rolls(self):
        self.state.add_equipment('eq_drill_01', 9)
        self.assertIsNone(self.state.try_rare_drop(PLANETS[8]))
        self.state.rng.random.assert_not_called()
        unit = self.state.available_units('eq_drill_01')[0]
        self.state.store_equipment(unit.equipment, unit.identifier)
        self.assertEqual(self.state.try_rare_drop(PLANETS[8]), 'item_core')
        self.now = 149.999
        self.assertIsNone(self.state.try_rare_drop(PLANETS[8]))
        self.now = 150
        self.assertEqual(self.state.try_rare_drop(PLANETS[8]), 'item_core')
        self.assertEqual(self.state.rewards['item_core'], 2)

    def test_player_and_minion_chances_use_strict_thresholds(self):
        for planet in PLANETS[6:]:
            for scale in (1, .35):
                self.state.rare_next_at[planet.rare_resource] = 0
                self.state.rng.random.return_value = planet.rare_chance*scale
                self.assertIsNone(self.state.try_rare_drop(planet, to_storage=True, chance_scale=scale))
                self.state.rng.random.return_value -= .000001
                self.assertEqual(self.state.try_rare_drop(planet, to_storage=True, chance_scale=scale), planet.rare_resource)

    def send(self, index=0):
        self.state.minions[index].owned = True
        if not self.state.minions[index].loadout:
            for category in ('drill','suit','oxygen'):
                image=f'eq_{category}_advanced'
                self.state.add_equipment(image,1)
                self.state.available_units(image)[0].level=3
                item=next(item for item in self.state.inventory_items() if item.image==image)
                self.state.equip_minion(index,item)
        self.assertTrue(self.state.start_minion_dispatch(index, PLANETS[6])[0])
        return self.state.minions[index].dispatch

    def test_equipped_minion_delivers_common_loot_and_one_rare_bonus_once(self):
        mission = self.send()
        self.now = mission.home_at
        for _ in range(3):
            self.state.update_minion_dispatches()
        self.assertEqual(self.state.resource_storage['item_chip'], 1)
        self.assertTrue(all(self.state.resource_storage[image] == mission.quantity for image in mission.planet.resources))
        self.assertEqual(self.state.rng.random.call_count, 1)

    def test_partial_recall_and_late_delivery_never_roll_rare_bonus(self):
        mission = self.send()
        self.now = mission.gathering_at + mission.gather_seconds*.6
        self.assertTrue(self.state.recall_minion(0)[0])
        self.now = mission.home_at
        self.state.update_minion_dispatches()
        self.assertEqual(self.state.resource_storage['item_chip'], 0)
        self.now = 1190
        mission = self.send()
        self.now = mission.home_at + 20
        self.state.finish_session()
        self.assertEqual(self.state.resource_storage['item_chip'], 0)
        self.state.rng.random.assert_not_called()

    def test_delayed_missions_resolve_rare_cooldown_in_arrival_order(self):
        early = self.send(2)
        self.now = 20
        late = self.send(0)
        self.now = late.home_at
        self.state.update_minion_dispatches()
        self.assertEqual(self.state.resource_storage['item_chip'], 1)
        self.assertAlmostEqual(self.state.rare_next_at['item_chip'], early.storage_at + 75)

    def test_rental_core_reward_counts_both_quantity_and_equipment_tier(self):
        medium = Order(1, 'npc_expert', (('eq_drill_02', 2),))
        advanced = Order(2, 'npc_expert', ((ADVANCED_EQUIPMENT[0], 2),))
        mixed = Order(3, 'npc_expert', (('eq_drill_02', 1), (ADVANCED_EQUIPMENT[1], 1)))
        self.assertEqual(self.state.rental_reward(medium), ('item_core', 2))
        self.assertEqual(self.state.rental_reward(advanced), ('item_core', 4))
        self.assertEqual(self.state.rental_reward(mixed), ('item_core', 3))

    def test_upgrade_costs_rise_and_rental_probability_caps(self):
        for equipment in RECIPES:
            costs = [basic_upgrade_cost(EquipmentUnit(1, equipment, level)) for level in range(5)]
            self.assertTrue(all(a < b for a, b in zip(costs, costs[1:])))
        self.assertEqual([personal_upgrade_cost(level) for level in range(5)], [2,3,5,8,12])
        self.assertAlmostEqual(rental_success_probability((EquipmentUnit(1, 'eq_drill_01', 0),)), .9)
        self.assertAlmostEqual(rental_success_probability((EquipmentUnit(1, 'eq_drill_01', 4),)), .98)

    def test_session_end_blocks_direct_bonus_and_personal_crafting(self):
        self.now = self.state.session_end_at
        self.assertIsNone(self.state.try_rare_drop(PLANETS[8]))
        self.assertIsNone(self.state.try_rare_drop(PLANETS[8], to_storage=True, at=self.now+1))
        self.state.rewards['item_core'] = PERSONAL_CORE_COST
        self.assertFalse(self.state.craft_personal(PERSONAL_IDS[0])[0])


if __name__ == '__main__':
    unittest.main()
