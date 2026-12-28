import unittest
from shipping import shipping_fee


class ShippingTests(unittest.TestCase):
    def test_small_order(self):
        self.assertEqual(shipping_fee(120), 60)

    def test_negative_amount(self):
        with self.assertRaises(ValueError):
            shipping_fee(-1)
