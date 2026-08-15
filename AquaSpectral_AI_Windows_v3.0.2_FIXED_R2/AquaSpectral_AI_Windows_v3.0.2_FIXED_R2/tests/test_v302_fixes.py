import unittest
from unittest.mock import patch

from aquaspectral.locations import curated_locations, discover_water_bodies
from aquaspectral.satellite import analyze_location


class V302FixTests(unittest.TestCase):
    def test_demo_locations_include_altitude(self):
        rows = curated_locations('IN')
        self.assertGreater(len(rows), 0)
        self.assertTrue(all('altitude_m' in x for x in rows))
        self.assertTrue(all(isinstance(x['altitude_m'], (int, float)) for x in rows))
        self.assertTrue(all('judge' not in x['source'].lower() for x in rows))

    @patch('aquaspectral.locations._discover_overpass')
    @patch('aquaspectral.locations._discover_wikidata')
    def test_live_discovery_provider_fallback(self, wikidata, overpass):
        wikidata.side_effect = RuntimeError('primary unavailable')
        overpass.return_value = [
            {'name': 'Fallback Lake', 'type': 'Lake', 'lat': 1.0, 'lon': 2.0, 'altitude_m': None, 'source': 'OpenStreetMap live discovery'}
        ]
        result = discover_water_bodies('SG', limit=10)
        self.assertTrue(result['available'])
        self.assertTrue(result['provider_fallback_used'])
        self.assertEqual(result['locations'][0]['name'], 'Fallback Lake')

    @patch('aquaspectral.satellite.reverse_geocode', return_value='Test Water')
    @patch('aquaspectral.satellite.tile_url_for_item', return_value=None)
    @patch('aquaspectral.satellite.point_values')
    @patch('aquaspectral.satellite.search_scenes')
    def test_smart_nearby_water_recovery(self, search_scenes, point_values, tile_url, reverse_geocode):
        scene = {
            'id': 'scene-1',
            'properties': {'datetime': '2026-08-01T00:00:00Z', 'eo:cloud_cover': 10},
            'assets': {},
            'links': [],
        }
        search_scenes.return_value = [scene]
        target_lat, target_lon = 11.0, 77.0

        def values(_item, lat, lon, *args, **kwargs):
            # Exact point looks like land; any nearby sample is explicitly SCL water.
            if abs(lat - target_lat) < 1e-10 and abs(lon - target_lon) < 1e-10:
                return {'B03': 100.0, 'B04': 150.0, 'B05': 160.0, 'B08': 300.0, 'B11': 250.0, 'SCL': 4.0}
            return {'B03': 500.0, 'B04': 300.0, 'B05': 450.0, 'B08': 100.0, 'B11': 80.0, 'SCL': 6.0}

        point_values.side_effect = values
        result = analyze_location(
            target_lat, target_lon,
            sample_radius_m=30,
            allow_nearby_water=True,
            max_scene_trials=1,
        )
        self.assertFalse(result.center_is_water)
        self.assertTrue(result.used_nearby_water)
        self.assertGreater(result.water_sample_count, 0)
        self.assertTrue(result.aggregate_bands)


if __name__ == '__main__':
    unittest.main()
