import random
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
import sdl2
from game_state import GameState
from main import Game
from order_board_view import OrderBoardView, UNLOCK
from orders import Order
from workshop import ORDER_BOARD_POSITIONS


class OrderBoardTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.state = GameState(clock=lambda: self.now, rng=random.Random(12))
        self.state.rewards['item_core'] = 15

    def test_unlock_costs_are_independent_and_only_charged_once(self):
        self.assertEqual([s.unlocked for s in self.state.order_boards], [True,False,False])
        first = self.state.current_order
        for index, remaining in ((2,5),(1,0)):
            self.assertTrue(self.state.unlock_order_board(index)[0])
            self.assertEqual(self.state.rewards['item_core'],remaining)
            self.assertFalse(self.state.unlock_order_board(index)[0])
            self.assertEqual(self.state.rewards['item_core'],remaining)
        self.assertIs(self.state.current_order,first)
        self.assertEqual(len({b.order.identifier for b in self.state.order_boards}),3)

    def test_missing_core_invalid_index_and_deadline_leave_boards_locked(self):
        self.state.rewards['item_core'] = 4
        for index in (-1,True,3,1,2):
            self.assertFalse(self.state.unlock_order_board(index)[0])
        self.assertEqual(self.state.rewards['item_core'],4)
        self.state.rewards['item_core'] = 999
        self.now = 1200
        self.assertFalse(self.state.unlock_order_board(1)[0])
        self.assertFalse(self.state.order_boards[1].unlocked)

    def test_other_board_orders_and_timers_survive_sale_and_switch(self):
        self.state.unlock_order_board(1)
        self.state.unlock_order_board(2)
        first = self.state.current_order
        self.state.selected_order_board = 1
        order = self.state.current_order
        for image,count in order.requirements:
            self.state.add_equipment(image,count)
        self.assertFalse(self.state.sell_order(first.identifier)[0])
        self.assertTrue(self.state.sell_order(order.identifier)[0])
        self.assertIsNone(self.state.current_order)
        self.assertEqual(self.state.next_customer_at,8)
        self.state.selected_order_board = 0
        self.assertIs(self.state.current_order,first)
        self.now = 7.999
        self.state.update_customers()
        self.assertIsNone(self.state.order_boards[1].order)
        self.now = 8
        self.state.update_customers()
        self.assertIsNotNone(self.state.order_boards[1].order)
        self.assertIs(self.state.current_order,first)

    def test_rental_returns_when_another_board_is_selected(self):
        self.state.unlock_order_board(1)
        self.state.selected_order_board = 1
        self.state.current_order = Order(900,'npc_novice',(('eq_drill_01',1),))
        self.state.add_equipment('eq_drill_01',1)
        unit = self.state.available_units('eq_drill_01')[0]
        self.assertTrue(self.state.start_rental(900)[0])
        self.state.selected_order_board = 0
        first = self.state.current_order
        self.state.rng.random = lambda: 0
        self.now = 45
        self.state.update_rentals()
        self.assertIs(self.state.current_order,first)
        self.assertIs(self.state.available_units('eq_drill_01')[0],unit)
        self.assertEqual(self.state.rewards['item_chip'],1)

    def test_world_click_opens_correct_unlock_panel_and_space_unlocks(self):
        game = SimpleNamespace(state=self.state,tutorial=None,customer_board=Mock(),player=SimpleNamespace(moving=True,walk_time=2),feedback='',close_panel=Mock())
        game.open_station = Game.open_station.__get__(game)
        view = OrderBoardView(game)
        for index in (1,2):
            x,y = ORDER_BOARD_POSITIONS[index]
            self.assertTrue(view.click_world(x,y+45))
            self.assertEqual(self.state.selected_order_board,index)
            self.assertIsNotNone(game.station_opened_at)
            self.assertTrue(view.locked)
            view.handle_key(sdl2.SDLK_SPACE)
            self.assertFalse(view.locked)
            self.assertFalse(game.player.moving)
        self.assertEqual(self.state.rewards['item_core'],0)
        view.handle_key(sdl2.SDLK_TAB)
        game.customer_board.handle_key.assert_called_with(sdl2.SDLK_TAB)

    def test_new_session_resets_expansion(self):
        self.state.unlock_order_board(1)
        fresh = GameState()
        self.assertEqual([b.unlocked for b in fresh.order_boards],[True,False,False])


if __name__ == '__main__':
    unittest.main()
