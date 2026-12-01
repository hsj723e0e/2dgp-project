import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from customer_board import CustomerBoard
from game_state import GameState
from orders import CUSTOMER_NAMES, Order
from soundscape import CUE_VOLUMES, CUSTOMER_CUES


class CustomerAudioTests(unittest.TestCase):
    def create_board(self, customer):
        state = GameState(clock=lambda: 0, starter_equipment=True)
        state.current_order = Order(1, customer, (("eq_drill_01", 1),))
        return CustomerBoard(SimpleNamespace(state=state, audio=Mock(), feedback=""))

    def test_each_valid_customer_action_uses_its_own_cue(self):
        self.assertEqual(set(CUSTOMER_CUES), set(CUSTOMER_NAMES))
        all_cues = []
        for customer, actions in CUSTOMER_CUES.items():
            with self.subTest(customer=customer):
                expected = {"sell", "decline"}
                if customer != "npc_tourist":
                    expected.add("rent")
                self.assertEqual(set(actions), expected)
                all_cues.extend(actions.values())

                board = self.create_board(customer)
                board.sell()
                board.game.audio.play.assert_called_once_with(actions["sell"])
                board.confirm_selection()
                self.assertTrue(board.game.feedback_success)
                board.game.audio.play.assert_called_once()

                board = self.create_board(customer)
                board.decline()
                board.game.audio.play.assert_called_once_with(actions["decline"])

                board = self.create_board(customer)
                board.rent()
                if "rent" not in actions:
                    self.assertFalse(board.game.feedback_success)
                    board.game.audio.play.assert_not_called()
                    continue
                board.game.audio.play.assert_called_once_with("select")
                board.game.audio.play.reset_mock()
                board.chosen_units = [board.game.state.available_units("eq_drill_01")[0].identifier]
                board.confirm_selection()
                self.assertTrue(board.game.feedback_success)
                board.game.audio.play.assert_called_once_with(actions["rent"])

        self.assertTrue(set(all_cues) <= CUE_VOLUMES.keys())
        self.assertEqual(len(all_cues), len(set(all_cues)))
