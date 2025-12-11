import unittest
from geopath import handle_coordinates

class TestHandleCoordinates(unittest.TestCase):
    def test_lat_lon_to_geo_x_y_coordinates(self):
        # Test with known input and output (values are illustrative)
        lon, lat = -100.0, 40.0
        x, y = handle_coordinates.lat_lon_to_geo_x_y_coordinates(lon, lat)
        self.assertIsInstance(x, float)
        self.assertIsInstance(y, float)

    def test_get_non_geometric_x_y_coord_out_of_bounds(self):
        # Dummy transform and grid size
        class DummyTransform:
            def __invert__(self):
                return lambda xy: (0, 0)
        with self.assertRaises(ValueError):
            handle_coordinates.get_non_geometric_x_y_coord(1e10, 1e10, DummyTransform(), 10, 10)

if __name__ == "__main__":
    unittest.main()
