import unittest

from aquaspectral.algorithms import (
    SpectralIndices,
    classify_quality,
    compute_indices,
    is_cloud_scl,
    is_water_pixel,
    robust_median_bands,
)


class AlgorithmTests(unittest.TestCase):
    def test_indices(self):
        bands = {"B03": 500.0, "B04": 300.0, "B05": 450.0, "B08": 100.0, "B11": 80.0}
        x = compute_indices(bands)
        self.assertAlmostEqual(x.ndwi, (500-100)/(500+100), places=6)
        self.assertAlmostEqual(x.ndti, (300-500)/(300+500), places=6)
        self.assertAlmostEqual(x.ndci, (450-300)/(450+300), places=6)
        self.assertAlmostEqual(x.mndwi, (500-80)/(500+80), places=6)

    def test_scl_water(self):
        x = SpectralIndices(ndwi=-0.2, mndwi=-0.2, ndti=0.0, ndci=0.0)
        self.assertTrue(is_water_pixel(x, scl=6))
        self.assertTrue(is_cloud_scl(9))
        self.assertFalse(is_water_pixel(x, scl=9))

    def test_index_water(self):
        x = SpectralIndices(ndwi=0.3, mndwi=0.2, ndti=0.1, ndci=0.1)
        self.assertTrue(is_water_pixel(x, scl=4))

    def test_median(self):
        out = robust_median_bands([
            {"B03": 10, "B04": 20},
            {"B03": 30, "B04": 40},
            {"B03": 1000, "B04": 60},
        ])
        self.assertEqual(out["B03"], 30.0)
        self.assertEqual(out["B04"], 40.0)

    def test_quality_bounds(self):
        x = SpectralIndices(ndwi=0.4, mndwi=0.3, ndti=0.5, ndci=0.5)
        q = classify_quality(x, 1.0)
        self.assertGreaterEqual(q.risk_score, 0)
        self.assertLessEqual(q.risk_score, 100)
        self.assertIn(q.grade, "ABCDE")


if __name__ == "__main__":
    unittest.main()
