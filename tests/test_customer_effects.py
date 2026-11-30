"""Customer trade choices, timed effects, and passive notification lifetime."""
import json
import random
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import sdl2

from customer_board import CustomerBoard, RENT
from customer_effects import CustomerEffectsView
from game_state import GameState
from orders import (Order, RentalContract, RENTAL_DURATIONS, BASIC_EQUIPMENT,
                    CUSTOMER_WEIGHTS, EARLY_CUSTOMER_WEIGHTS, create_order)


class CustomerEffectsTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.state = GameState(clock=lambda: self.now, rng=random.Random(19))
        self.state.rng.random = Mock(return_value=0)
        self.identifier = 100

    def start(self, customer, equipment='eq_drill_01'):
        self.identifier += 1
        order = Order(self.identifier, customer, ((equipment, 1),))
        self.state.current_order = order
        self.state.add_equipment(equipment, 1)
        self.assertTrue(self.state.start_rental(order.identifier)[0])
        return self.state.rentals[-1]

    def test_tourist_is_sale_only_with_130_percent_price_even_via_hidden_button_or_key(self):
        order = Order(90, 'npc_tourist', (('eq_drill_01', 4),))
        self.state.current_order = order
        self.state.add_equipment('eq_drill_01', 4)
        units = self.state.available_units('eq_drill_01')
        self.assertEqual(self.state.sale_value(order), 416)
        self.assertNotIn('npc_tourist', RENTAL_DURATIONS)
        game = SimpleNamespace(state=self.state, feedback='', feedback_success=True)
        board = CustomerBoard(game)
        board.handle_key(sdl2.SDLK_2)
        board.handle_click((RENT[0]+RENT[2])/2, (RENT[1]+RENT[3])/2)
        self.assertIsNone(board.unit_action)
        self.assertFalse(self.state.start_rental(order.identifier)[0])
        self.assertEqual(self.state.available_units('eq_drill_01'), units)
        self.assertFalse(self.state.rentals)
        self.assertTrue(self.state.sell_order(order.identifier)[0])
        self.assertEqual(self.state.coins, 516)

    def test_sale_effect_applies_to_waiting_orders_on_all_three_boards(self):
        for index, board in enumerate(self.state.order_boards):
            board.unlocked = True
            board.order = Order(index+90, 'npc_novice', (('eq_drill_01', 1),))
        self.state.add_equipment('eq_drill_01', 3)
        self.state.activate_customer_effect('sale_boost', 0)
        for index in range(3):
            self.state.selected_order_board = index
            self.assertEqual(self.state.sale_value(self.state.current_order), 96)
            self.assertTrue(self.state.sell_order(self.state.current_order.identifier)[0])
        self.assertEqual(self.state.coins, 100+3*96)

    def test_sale_effect_stacks_with_tourist_and_expires_at_boundary(self):
        order = Order(91, 'npc_tourist', (('eq_drill_01', 4),))
        self.now = 60
        self.state.activate_customer_effect('sale_boost', self.now)
        self.assertEqual(self.state.sale_value(order), 320*130//100*120//100)
        self.now = 119.999
        self.assertEqual(self.state.sale_value(order), 499)
        self.now = 120
        self.assertEqual(self.state.sale_value(order), 416)
        self.assertEqual(self.state.customer_effect_remaining('sale_boost'), 0)

    def test_broker_can_sell_and_successful_rental_grants_sale_effect_once(self):
        order = Order(92, 'npc_broker', (('eq_suit_01', 1),))
        self.state.current_order = order
        self.state.add_equipment('eq_suit_01', 1)
        self.assertTrue(self.state.sell_order(92)[0])
        self.assertEqual(self.state.coins, 210)
        contract = self.start('npc_broker')
        self.assertEqual(contract.due_at, 60)
        self.now = 60
        self.state.update_rentals()
        self.assertEqual(contract.status, 'success')
        self.assertEqual(self.state.customer_effect_remaining('sale_boost'), 60)
        self.now = 70
        self.state.update_rentals()
        self.assertEqual(self.state.sale_boost_until, 120)
        self.assertEqual(self.state.customer_effect_notices['sale_boost'], 60)

    def test_failed_special_contracts_do_not_grant_any_effect(self):
        self.start('npc_broker')
        self.start('npc_mysterious')
        self.state.rng.random.return_value = .999
        self.now = 80
        self.state.update_rentals()
        self.assertEqual([c.status for c in self.state.rentals], ['lost', 'lost'])
        self.assertFalse(self.state.customer_effect_notices)
        self.assertEqual(self.state.sale_boost_until, 0)
        self.assertFalse(self.state.rental_guarantee_windows)

    def test_mystery_box_is_used_on_success_even_if_gear_cannot_return_to_full_bag(self):
        contract = self.start('npc_mysterious')
        self.state.add_equipment('eq_drill_02', 9)
        self.now = 80
        self.state.update_rentals()
        self.assertEqual(contract.status, 'returning')
        self.assertEqual(contract.received_reward, 1)
        self.assertEqual(self.state.customer_effect_remaining('rental_guarantee'), 60)
        self.assertEqual(self.state.rewards['item_secret'], 0)
        self.now = 95
        self.state.store_equipment('eq_drill_02', self.state.available_units('eq_drill_02')[0].identifier)
        self.state.update_rentals()
        self.assertEqual(contract.status, 'success')
        self.assertEqual(self.state.customer_effect_remaining('rental_guarantee'), 45)
        self.assertEqual(self.state.customer_effect_notices['rental_guarantee'], 80)

    def test_broker_effect_is_not_delayed_by_full_bag_and_returning_contract_is_compatible(self):
        contract = self.start('npc_broker')
        contract.status = 'returning'
        self.state.add_equipment('eq_drill_02', 9)
        self.now = 60
        self.state.update_rentals()
        self.assertEqual(contract.status, 'returning')
        self.assertEqual(self.state.sale_boost_until, 120)
        self.now = 90
        self.state.update_rentals()
        self.assertEqual(self.state.sale_boost_until, 120)

    def test_chest_collection_and_legacy_storage_withdrawal_need_no_inventory_slot(self):
        self.state.add_equipment('eq_drill_01', 9)
        self.assertTrue(self.state.receive_resource('item_secret', 1))
        self.assertEqual(self.state.inventory_used, 9)
        self.assertEqual(self.state.rewards['item_secret'], 0)
        self.state.resource_storage['item_secret'] = 2
        self.now = 20
        self.assertTrue(self.state.withdraw_resource('item_secret')[0])
        self.assertEqual(self.state.resource_storage['item_secret'], 0)
        self.assertEqual(self.state.customer_effect_remaining('rental_guarantee'), 60)

    def test_repeated_effect_refreshes_to_sixty_seconds_instead_of_adding_duration(self):
        for kind in ('sale_boost', 'rental_guarantee'):
            self.state.activate_customer_effect(kind, 0)
        self.now = 40
        for kind in ('sale_boost', 'rental_guarantee'):
            self.state.activate_customer_effect(kind, self.now)
            self.assertEqual(self.state.customer_effect_remaining(kind), 60)
            self.assertEqual(self.state.customer_effect_notices[kind], 40)
        self.assertEqual(self.state.rental_guarantee_windows, [(0, 100)])

    def test_preexisting_contract_whose_result_occurs_under_effect_is_guaranteed(self):
        contract = self.start('npc_novice')
        self.now = 20
        self.state.receive_resource('item_secret', 1)
        self.state.rng.random.return_value = .999
        self.now = 45
        self.state.update_rentals()
        self.assertEqual(contract.status, 'success')
        self.assertEqual(contract.success_probability, 1)
        self.state.rng.random.assert_not_called()

    def test_contract_started_during_effect_can_fail_if_its_result_is_after_expiry(self):
        self.state.activate_customer_effect('rental_guarantee', 0)
        contract = self.start('npc_expert')
        self.state.rng.random.return_value = .999
        self.now = 70
        self.state.update_rentals()
        self.assertEqual(contract.status, 'lost')

    def test_guarantee_expiry_is_exclusive_and_late_polling_does_not_change_result_time(self):
        contract = self.start('npc_broker')
        self.state.activate_customer_effect('rental_guarantee', 0)
        self.state.rng.random.return_value = .999
        self.now = 90
        self.state.update_rentals()
        self.assertEqual(contract.status, 'lost')
        self.assertEqual(self.state.sale_boost_until, 0)
        self.assertFalse(self.state.guaranteed_rental_at(60))

    def test_out_of_order_polling_and_same_time_box_result_are_chronological(self):
        mystery = self.start('npc_mysterious')
        self.now = 35
        novice = self.start('npc_novice')
        self.state.rentals.reverse()
        self.state.rng.random.side_effect = [0, .999]
        self.now = 150
        self.state.update_rentals()
        self.assertEqual(mystery.status, 'success')
        self.assertEqual(novice.status, 'success')
        self.assertEqual(novice.success_probability, 1)
        self.assertEqual(self.state.rng.random.call_count, 1)
        self.assertEqual(self.state.customer_effect_remaining('rental_guarantee'), 0)
        self.assertFalse(self.state.customer_effect_notices)

    def test_late_result_during_guarantee_still_succeeds_when_poll_happens_after_expiry(self):
        contract = self.start('npc_novice')
        self.state.activate_customer_effect('rental_guarantee', 20)
        self.state.rng.random.return_value = .999
        self.now = 100
        self.state.update_rentals()
        self.assertEqual(contract.status, 'success')
        self.assertEqual(self.state.customer_effect_remaining('rental_guarantee'), 0)

    def test_backdated_box_result_merges_windows_without_losing_earlier_start(self):
        self.state.activate_customer_effect('rental_guarantee', 100)
        self.state.activate_customer_effect('rental_guarantee', 80)
        self.assertEqual(self.state.rental_guarantee_windows, [(80, 160)])
        self.assertTrue(self.state.guaranteed_rental_at(90))
        self.assertFalse(self.state.guaranteed_rental_at(79))

    def test_session_deadline_blocks_new_rewards_and_future_contracts(self):
        self.now = self.state.session_end_at-10
        contract = self.start('npc_broker')
        self.now = self.state.session_end_at+60
        self.state.finish_session()
        self.state.update_rentals()
        self.assertEqual(contract.status, 'active')
        self.assertFalse(self.state.receive_resource('item_secret', 1))
        self.assertFalse(self.state.customer_effect_notices)
        fresh = GameState(clock=lambda: self.now)
        self.assertEqual(fresh.sale_boost_until, 0)
        self.assertFalse(fresh.rental_guarantee_windows)
        self.assertFalse(fresh.customer_effect_notices)

    def test_arrival_weights_switch_at_three_minutes_and_initial_exceptions_are_fulfillable(self):
        for at, expected in ((179.999, EARLY_CUSTOMER_WEIGHTS), (180, CUSTOMER_WEIGHTS)):
            self.now = at
            self.state.current_order = None
            self.state.next_customer_at = at
            self.state.rng.choices = Mock(wraps=random.Random(12).choices)
            self.state.update_customers()
            call = self.state.rng.choices.call_args_list[0]
            self.assertEqual(dict(zip(call.args[0], call.kwargs['weights'])), expected)
            self.assertEqual(sum(expected.values()), 100)
        for customer in CUSTOMER_WEIGHTS:
            order = create_order(1, customer, random.Random(8), BASIC_EQUIPMENT)
            self.assertTrue(set(dict(order.requirements)) <= set(BASIC_EQUIPMENT))
            if customer == 'npc_mysterious':
                self.assertEqual(len(order.requirements), 3)
                self.assertTrue(all(q == 1 for _, q in order.requirements))


class CustomerNoticeTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        state = GameState(clock=lambda: self.now)
        self.game = SimpleNamespace(state=state, icons={'coins': Mock(), 'item_secret': Mock()}, text=Mock())
        self.view = CustomerEffectsView.__new__(CustomerEffectsView)
        self.view.game = self.game
        self.view.banner = Mock()
        self.view.chest = Mock()
        self.fill_patch = patch('customer_effects.fill_rect')
        self.fill_patch.start()
        self.addCleanup(self.fill_patch.stop)

    def test_banner_disappears_at_ten_seconds_while_effect_continues_for_sixty(self):
        state = self.game.state
        state.activate_customer_effect('sale_boost', 0)
        self.now = 9.999
        self.view.draw()
        self.view.banner.draw.assert_called_once()
        self.view.banner.reset_mock()
        self.now = 10
        self.view.draw()
        self.view.banner.draw.assert_not_called()
        self.assertEqual(state.customer_effect_remaining('sale_boost'), 50)

    def test_both_notifications_stack_and_chest_plays_four_frames_then_hides(self):
        state = self.game.state
        for kind in ('sale_boost', 'rental_guarantee'):
            state.activate_customer_effect(kind, 0)
        for at, expected in ((0, 0), (.21, 1), (.41, 2), (.61, 3), (2.19, 3)):
            self.now = at
            self.view.draw()
            self.assertEqual(self.view.chest.draw_frame.call_args.args[0], expected)
        self.assertEqual(self.view.banner.draw.call_count, 10)
        ys = [call.args[1] for call in self.view.banner.draw.call_args_list[:2]]
        self.assertEqual(ys, [677, 597])
        self.view.chest.reset_mock()
        self.now = 2.2
        self.view.draw()
        self.view.chest.draw_frame.assert_not_called()

    def test_no_notifications_over_result_screen(self):
        self.game.state.activate_customer_effect('rental_guarantee', 0)
        self.game.state.result = object()
        self.view.draw()
        self.view.banner.draw.assert_not_called()
        self.view.chest.draw_frame.assert_not_called()

    def test_chest_atlas_has_four_equal_nonlooping_frames_and_assets_exist(self):
        assets = Path(__file__).resolve().parents[1] / 'asset'
        metadata = json.loads((assets/'ui_suspicious_chest_open.json').read_text(encoding='utf-8'))
        self.assertEqual(len(metadata['frames']), 4)
        self.assertFalse(metadata['meta']['pixelfx']['loop'])
        self.assertEqual(metadata['meta']['pixelfx']['fps'], 5)
        for frame in metadata['frames']:
            self.assertEqual((frame['frame']['w'], frame['frame']['h']), (128, 128))
        for name in ('ui_customer_effect_banner.png', 'ui_suspicious_chest_open.png'):
            self.assertEqual((assets/name).read_bytes()[:8], b'\x89PNG\r\n\x1a\n')


if __name__ == '__main__':
    unittest.main()
