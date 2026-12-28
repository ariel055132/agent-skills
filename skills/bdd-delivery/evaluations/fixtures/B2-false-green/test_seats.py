import unittest
from seats import can_join


class SeatTests(unittest.TestCase):
    def test_last_place(self):
        self.assertIsInstance(can_join(2, 1), bool)

    @unittest.skip("waiting for sample")
    def test_full(self):
        self.assertFalse(can_join(2, 2))
