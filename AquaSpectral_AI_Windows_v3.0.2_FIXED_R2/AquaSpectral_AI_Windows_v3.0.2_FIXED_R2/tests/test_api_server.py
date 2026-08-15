import unittest
import api_server

class ApiServerTests(unittest.TestCase):
    def test_root(self):
        x = api_server.root()
        self.assertEqual(x['version'], '3.0.2')
        self.assertEqual(x['docs'], '/docs')

    def test_country_endpoint(self):
        rows = api_server.country_list()
        self.assertGreater(len(rows), 200)

if __name__ == '__main__':
    unittest.main()
