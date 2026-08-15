import unittest
from aquaspectral.reporting import build_report_payload

class ReportingTests(unittest.TestCase):
    def test_hash_and_provenance(self):
        analysis = {
            'target_lat': 1.0, 'target_lon': 2.0, 'altitude_m': 3.0, 'place_name':'Test',
            'latest_catalog_scene_utc':'2026-08-14T00:00:00Z', 'tested_scene_count':1,
            'scene': {'item_id':'scene-x','acquired_utc':'2026-08-13T00:00:00Z','source_provider':'Provider','collection':'sentinel-2-l2a','queried_utc':'2026-08-14T00:00:01Z','scene_age_hours':24.0}
        }
        p = build_report_payload(analysis, {'ndwi':.2}, {'grade':'A'}, {}, coordinate_display={'latitude_dms':'1° N'})
        self.assertEqual(len(p['sha256']), 64)
        self.assertEqual(p['provenance']['satellite_item_id'], 'scene-x')
        self.assertEqual(p['system'], 'AquaSpectral AI 3.0.2')

if __name__ == '__main__':
    unittest.main()
