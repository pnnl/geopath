import pytest
import rasterio

from geopath import handle_coordinates


class TestLatLonToGeoXYCoordinates:
    def test_returns_floats(self):
        lon, lat = -100.0, 40.0
        x, y = handle_coordinates.lat_lon_to_geo_x_y_coordinates(lon, lat)
        assert isinstance(x, float)
        assert isinstance(y, float)

    def test_known_value(self):
        # Fixed reference point, verified against a known-good reprojection
        # from EPSG:4326 to ESRI:102003 (Albers Equal Area Conic).
        x, y = handle_coordinates.lat_lon_to_geo_x_y_coordinates(-121.69, 45.36)
        assert round(x) == -1987671
        assert round(y) == 1149286

    def test_different_points_give_different_coordinates(self):
        x1, y1 = handle_coordinates.lat_lon_to_geo_x_y_coordinates(-121.69, 45.36)
        x2, y2 = handle_coordinates.lat_lon_to_geo_x_y_coordinates(-122.0, 46.0)
        assert (x1, y1) != (x2, y2)

    def test_custom_crs_roundtrip(self):
        # Reprojecting to EPSG:4326 (i.e. a no-op reprojection target==source)
        # should return (approximately) the original lon/lat.
        lon, lat = -100.0, 40.0
        x, y = handle_coordinates.lat_lon_to_geo_x_y_coordinates(
            lon, lat, initial_crs="EPSG:4326", target_crs="EPSG:4326"
        )
        assert x == pytest.approx(lon)
        assert y == pytest.approx(lat)


class TestGetNonGeometricXYCoord:
    def test_valid_coordinates_return_row_col(self, example_template_path):
        with rasterio.open(example_template_path) as src:
            transform = src.transform
            width, height = src.width, src.height
            # pick a coordinate at the center of the raster
            cx = (src.bounds.left + src.bounds.right) / 2
            cy = (src.bounds.bottom + src.bounds.top) / 2

        row, col = handle_coordinates.get_non_geometric_x_y_coord(
            cx, cy, transform, width, height
        )
        assert 0 <= row < height
        assert 0 <= col < width

    def test_out_of_bounds_raises_value_error(self, example_template_path):
        with rasterio.open(example_template_path) as src:
            transform = src.transform
            width, height = src.width, src.height

        # coordinates far outside the raster's extent
        with pytest.raises(ValueError):
            handle_coordinates.get_non_geometric_x_y_coord(
                1e10, 1e10, transform, width, height
            )

    def test_returns_integers(self, example_template_path):
        with rasterio.open(example_template_path) as src:
            transform = src.transform
            width, height = src.width, src.height
            cx = (src.bounds.left + src.bounds.right) / 2
            cy = (src.bounds.bottom + src.bounds.top) / 2

        row, col = handle_coordinates.get_non_geometric_x_y_coord(
            cx, cy, transform, width, height
        )
        assert isinstance(row, int)
        assert isinstance(col, int)


class TestGetStartGoalCoord:
    def test_returns_two_tuples(self, example_template_path):
        with rasterio.open(example_template_path) as src:
            transform = src.transform
            width, height = src.width, src.height

        start, goal = handle_coordinates.get_start_goal_coord(
            start_lat=37.6397, start_lon=-79.9538,
            goal_lat=37.5463, goal_lon=-80.3449,
            grid_transform=transform, grid_width=width, grid_height=height,
        )
        assert isinstance(start, tuple)
        assert isinstance(goal, tuple)
        assert len(start) == 2
        assert len(goal) == 2

    def test_start_and_goal_differ_for_different_points(self, example_template_path):
        with rasterio.open(example_template_path) as src:
            transform = src.transform
            width, height = src.width, src.height

        start, goal = handle_coordinates.get_start_goal_coord(
            start_lat=37.6397, start_lon=-79.9538,
            goal_lat=37.5463, goal_lon=-80.3449,
            grid_transform=transform, grid_width=width, grid_height=height,
        )
        assert start != goal

    def test_out_of_bounds_goal_raises(self, example_template_path):
        with rasterio.open(example_template_path) as src:
            transform = src.transform
            width, height = src.width, src.height

        with pytest.raises(ValueError):
            handle_coordinates.get_start_goal_coord(
                start_lat=37.6397, start_lon=-79.9538,
                goal_lat=0.0, goal_lon=0.0,  # nowhere near the sample raster
                grid_transform=transform, grid_width=width, grid_height=height,
            )
