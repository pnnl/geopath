from affine import Affine
import geopandas as gpd
from shapely.geometry import LineString

from geopath import process_output


class TestTransformCoordinates:
    def test_transforms_row_col_to_geo_coords(self):
        transform = Affine(1000, 0, 0, 0, -1000, 0)
        path = [(0, 0), (0, 1), (1, 1)]
        geo_coords = process_output.transform_coordinates(path, transform)
        assert geo_coords == [(0.0, 0.0), (1000.0, 0.0), (1000.0, -1000.0)]

    def test_empty_path_returns_empty_list(self):
        transform = Affine(1000, 0, 0, 0, -1000, 0)
        assert process_output.transform_coordinates([], transform) == []


class TestCreatePathGeometry:
    def test_creates_linestring(self):
        transform = Affine(1000, 0, 0, 0, -1000, 0)
        path = [(0, 0), (0, 1), (1, 1)]
        line = process_output.create_path_geometry(path, transform)
        assert line.geom_type == "LineString"

    def test_line_length_matches_expected_distance(self):
        transform = Affine(1000, 0, 0, 0, -1000, 0)
        path = [(0, 0), (0, 1), (1, 1)]
        line = process_output.create_path_geometry(path, transform)
        # (0,0)->(0,1) = 1000m, (0,1)->(1,1) = 1000m
        assert line.length == 2000.0


class TestCreateGeodataframe:
    def test_creates_geodataframe_with_default_crs(self):
        output_dict = {
            0: {"thous_usd": 123.45, "geometry": LineString([(0, 0), (1000, 0)])},
            1: {"thous_usd": 678.9, "geometry": LineString([(0, 0), (0, 2000)])},
        }
        gdf = process_output.create_geodataframe(output_dict)
        assert isinstance(gdf, gpd.GeoDataFrame)
        assert gdf.crs == "ESRI:102003"
        assert len(gdf) == 2

    def test_creates_geodataframe_with_custom_crs(self):
        output_dict = {
            0: {"thous_usd": 100.0, "geometry": LineString([(0, 0), (1, 1)])},
        }
        gdf = process_output.create_geodataframe(output_dict, crs="EPSG:4326")
        assert gdf.crs == "EPSG:4326"

    def test_preserves_non_geometry_columns(self):
        output_dict = {
            0: {"start_id": "bus_1", "thous_usd": 100.0, "geometry": LineString([(0, 0), (1, 1)])},
        }
        gdf = process_output.create_geodataframe(output_dict)
        assert "start_id" in gdf.columns
        assert gdf["start_id"].iloc[0] == "bus_1"


class TestGetLineLengthMeters:
    def test_returns_rounded_length(self):
        gdf = gpd.GeoDataFrame(
            {"geometry": [LineString([(0, 0), (1000, 0)])]}, crs="ESRI:102003"
        )
        assert process_output.get_line_length_meters(gdf) == 1000.0

    def test_rounds_to_two_decimal_places(self):
        gdf = gpd.GeoDataFrame(
            {"geometry": [LineString([(0, 0), (1000.126, 0)])]}, crs="ESRI:102003"
        )
        assert process_output.get_line_length_meters(gdf) == 1000.13
