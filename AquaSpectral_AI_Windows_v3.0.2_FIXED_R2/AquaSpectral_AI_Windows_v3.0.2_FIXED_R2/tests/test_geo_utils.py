import unittest
from aquaspectral.geo_utils import coordinate_display, decimal_from_direction

class GeoUtilsTests(unittest.TestCase):
    def test_directions(self):
        self.assertEqual(decimal_from_direction(11.5, 'N', 'latitude'), 11.5)
        self.assertEqual(decimal_from_direction(11.5, 'S', 'latitude'), -11.5)
        self.assertEqual(decimal_from_direction(77.2, 'E', 'longitude'), 77.2)
        self.assertEqual(decimal_from_direction(77.2, 'W', 'longitude'), -77.2)

    def test_dms(self):
        c = coordinate_display(-11.5, -77.25, 123.4)
        self.assertIn('S', c.latitude_dms)
        self.assertIn('W', c.longitude_dms)
        self.assertAlmostEqual(c.altitude_m, 123.4)

if __name__ == '__main__':
    unittest.main()
