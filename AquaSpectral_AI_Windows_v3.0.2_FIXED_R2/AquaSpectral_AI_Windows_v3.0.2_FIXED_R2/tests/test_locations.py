import unittest
from aquaspectral.locations import countries, curated_locations

class LocationTests(unittest.TestCase):
    def test_global_country_list(self):
        rows = countries()
        codes = {x['alpha_2'] for x in rows}
        self.assertGreater(len(rows), 200)
        self.assertIn('IN', codes)
        self.assertIn('CN', codes)
        self.assertIn('DE', codes)

    def test_india_presets(self):
        rows = curated_locations('IN')
        names = ' '.join(x['name'] for x in rows)
        self.assertIn('Thamirabarani', names)
        self.assertTrue(any(x['type'] == 'River' for x in rows))

if __name__ == '__main__':
    unittest.main()
