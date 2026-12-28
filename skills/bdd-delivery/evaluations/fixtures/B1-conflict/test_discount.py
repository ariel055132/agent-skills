import unittest
from discount import discount_applies


class DiscountTests(unittest.TestCase):
    def test_boundary(self):
        self.assertFalse(discount_applies(999))
        self.assertTrue(discount_applies(1000))
