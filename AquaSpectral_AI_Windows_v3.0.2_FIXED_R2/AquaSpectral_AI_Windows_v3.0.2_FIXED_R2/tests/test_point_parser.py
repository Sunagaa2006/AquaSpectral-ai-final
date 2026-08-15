import unittest

from aquaspectral.satellite import parse_point_response


class PointParserTests(unittest.TestCase):
    def test_new_assets_shape(self):
        payload = {
            "coordinates": [77.0, 11.0],
            "assets": [
                {"name": "B03", "values": [1234], "band_names": ["b1"]},
                {"name": "B04", "values": [1300], "band_names": ["b1"]},
            ],
        }
        out = parse_point_response(payload, ["B03", "B04"])
        self.assertEqual(out["B03"], 1234.0)
        self.assertEqual(out["B04"], 1300.0)

    def test_old_tuple_shape(self):
        payload = {
            "values": [
                ["B03", [1000], ["B03_b1"]],
                ["B04", [1100], ["B04_b1"]],
            ]
        }
        out = parse_point_response(payload, ["B03", "B04"])
        self.assertEqual(out, {"B03": 1000.0, "B04": 1100.0})

    def test_band_names_shape(self):
        payload = {"values": [1000, 1100], "band_names": ["B03", "B04"]}
        out = parse_point_response(payload, ["B03", "B04"])
        self.assertEqual(out["B03"], 1000.0)


if __name__ == "__main__":
    unittest.main()
