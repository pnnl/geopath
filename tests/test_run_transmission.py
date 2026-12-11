import math
import os

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest

from geopath import run_transmission


class TestGetDefaultLineSettings:
    def test_returns_expected_line_type(self):
        settings = run_transmission.get_default_line_settings()
        assert "single_circuit_230kv" in settings

    def test_default_conductor_and_structure_multipliers_present(self):
        settings = run_transmission.get_default_line_settings()
        line = settings["single_circuit_230kv"]
        assert line["acsr_multiplier"] == 1.0
        assert line["tubular_steel_multiplier"] == 1.0


class TestBuildConnectionDict:
    def test_from_dataframe(self):
        df = pd.DataFrame(
            [{"start_id": "a", "start_lat": 37.6, "start_lon": -79.9}]
        )
        connection_dict = run_transmission.build_connection_dict(connection_df=df)
        assert connection_dict[0]["start_id"] == "a"
        assert connection_dict[0]["run_id"] == 0

    def test_from_csv_file(self, example_connections_path):
        connection_dict = run_transmission.build_connection_dict(
            connection_file=example_connections_path
        )
        assert len(connection_dict) == 3
        assert connection_dict[0]["start_id"] == "bus_1"

    def test_run_id_assigned_per_row(self):
        df = pd.DataFrame(
            [
                {"start_id": "a"},
                {"start_id": "b"},
                {"start_id": "c"},
            ]
        )
        connection_dict = run_transmission.build_connection_dict(connection_df=df)
        assert [connection_dict[i]["run_id"] for i in range(3)] == [0, 1, 2]


class TestGetRunLineSettings:
    def test_extracts_expected_fields(self):
        line_settings = run_transmission.get_default_line_settings()
        initial_cost, conductor_mult, structure_mult, row_width = (
            run_transmission.get_run_line_settings(
                "single_circuit_230kv", line_settings, "acsr_multiplier", "tubular_steel_multiplier",
            )
        )
        assert initial_cost == 636492
        assert conductor_mult == 1.0
        assert structure_mult == 1.0
        assert row_width == 38


class TestGetBaselineTransmissionCost:
    def test_multiplies_inputs(self):
        cost = run_transmission.get_baseline_transmission_cost(
            initial_cost=1000, conductor_multiplier=2.0, structure_multiplier=1.5,
        )
        assert cost == 3000.0

    def test_unity_multipliers_return_initial_cost(self):
        cost = run_transmission.get_baseline_transmission_cost(
            initial_cost=636492, conductor_multiplier=1.0, structure_multiplier=1.0,
        )
        assert cost == 636492


class TestCreateGeodataframe:
    def test_missing_geometry_logs_error_and_returns_empty_gdf(self, caplog):
        output_dict = {0: {"thous_usd": 100.0}}
        gdf = run_transmission.create_geodataframe(output_dict)
        assert isinstance(gdf, gpd.GeoDataFrame)
        assert gdf.empty


class TestRouteSingleConnection:
    """
    Tests route_single_connection directly (the function that gets
    parallelized by run_router_parallel) against the real sample dataset,
    without going through the full run() pipeline.
    """

    def _run_dict(self, **overrides):
        base = {
            "start_id": "bus_1", "start_lat": 37.6397, "start_lon": -79.9538,
            "goal_id": "bus_2", "goal_lat": 37.5463, "goal_lon": -80.3449,
            "line_type": "single_circuit_230kv", "conductor": "acss", "structure": "tubular_steel",
        }
        base.update(overrides)
        return base

    def test_successful_route_returns_cost_and_geometry(self, example_grid_setup):
        run_id, result = run_transmission.route_single_connection(
            run_id=0, run_dict=self._run_dict(), **example_grid_setup,
        )
        assert run_id == 0
        assert result["thous_usd"] > 0
        assert result["geometry"].geom_type == "LineString"

    def test_same_start_and_goal_returns_zero_cost(self, example_grid_setup):
        run_dict = self._run_dict(
            goal_id="bus_1_dup", goal_lat=37.6397, goal_lon=-79.9538,
        )
        run_id, result = run_transmission.route_single_connection(
            run_id=0, run_dict=run_dict, **example_grid_setup,
        )
        assert result["thous_usd"] == 0
        assert result["geometry"] is np.nan or (
            isinstance(result["geometry"], float) and math.isnan(result["geometry"])
        )

    def test_unreachable_goal_returns_nan_cost(self, example_grid_setup, caplog):
        import copy

        setup = copy.deepcopy(example_grid_setup)
        # wall off a full column between the sample start/goal grid cells
        # (start is at col 47, goal at col 16 in this sample dataset) so
        # the goal becomes unreachable.
        setup["navigation_grid"][:, 30] = -1

        run_id, result = run_transmission.route_single_connection(
            run_id=0, run_dict=self._run_dict(), verbose=True, **setup,
        )
        assert math.isnan(result["thous_usd"])
        assert result["geometry"] is np.nan or (
            isinstance(result["geometry"], float) and math.isnan(result["geometry"])
        )

    def test_out_of_bounds_start_raises(self, example_grid_setup):
        run_dict = self._run_dict(start_lat=0.0, start_lon=0.0)
        with pytest.raises(ValueError):
            run_transmission.route_single_connection(
                run_id=0, run_dict=run_dict, **example_grid_setup,
            )

    def test_warn_after_seconds_does_not_affect_fast_route(self, example_grid_setup):
        # with a generous timeout, a fast route should complete normally
        # and not trigger the "taking longer than" warning path.
        run_id, result = run_transmission.route_single_connection(
            run_id=0, run_dict=self._run_dict(), warn_after_seconds=30, **example_grid_setup,
        )
        assert result["thous_usd"] > 0

    def test_missing_start_id_falls_back_to_default(self, example_grid_setup):
        run_dict = self._run_dict()
        del run_dict["start_id"]
        del run_dict["goal_id"]
        run_id, result = run_transmission.route_single_connection(
            run_id=5, run_dict=run_dict, **example_grid_setup,
        )
        # should not raise -- falls back to f"start_{run_id}"/f"goal_{run_id}"
        assert result["thous_usd"] > 0


@pytest.mark.integration
class TestRunWithConfigFile:
    """
    End-to-end tests against the real bundled sample dataset
    (example_data/), exercising the full config-file + CSV routing path
    with the real A* router -- not mocked. These routes solve in under a
    couple of seconds against the small sample rasters.
    """

    def test_routes_all_sample_connections(self, example_data_dir, monkeypatch):
        monkeypatch.chdir(example_data_dir)
        gdf = run_transmission.run(config_file="config.toml")

        assert isinstance(gdf, gpd.GeoDataFrame)
        assert len(gdf) == 3
        assert set(gdf["start_id"]) == {"bus_1", "bus_3", "bus_5"}

    def test_routed_lines_have_positive_cost_and_length(self, example_data_dir, monkeypatch):
        monkeypatch.chdir(example_data_dir)
        gdf = run_transmission.run(config_file="config.toml")

        assert (gdf["thous_usd"] > 0).all()
        assert (gdf["length_km"] > 0).all()

    def test_routed_length_exceeds_straight_line_distance(self, example_data_dir, monkeypatch):
        # the sample Appalachian routes were specifically chosen to require
        # detouring around real exclusion zones, so the routed length
        # should always exceed the straight-line distance.
        monkeypatch.chdir(example_data_dir)
        gdf = run_transmission.run(config_file="config.toml")
        gdf_proj = gdf.to_crs("ESRI:102003")

        for _, row in gdf_proj.iterrows():
            coords = list(row.geometry.coords)
            straight_line_km = (
                ((coords[0][0] - coords[-1][0]) ** 2 + (coords[0][1] - coords[-1][1]) ** 2) ** 0.5
            ) / 1000
            assert row["length_km"] > straight_line_km

    def test_output_file_written_as_shapefile(self, example_data_dir, monkeypatch, tmp_path):
        monkeypatch.chdir(example_data_dir)
        output_path = str(tmp_path / "test_routes.shp")
        run_transmission.run(config_file="config.toml", output_file=output_path)

        assert os.path.exists(output_path)
        gdf = gpd.read_file(output_path)
        assert len(gdf) == 3

    def test_output_file_requires_shp_extension(self, example_data_dir, monkeypatch, tmp_path):
        monkeypatch.chdir(example_data_dir)
        bad_output_path = str(tmp_path / "test_routes.geojson")
        with pytest.raises(ValueError):
            run_transmission.run(config_file="config.toml", output_file=bad_output_path)

    def test_run_with_connection_dataframe_instead_of_csv(self, example_data_dir, monkeypatch):
        monkeypatch.chdir(example_data_dir)
        connection_df = pd.read_csv("connections.csv").head(1)
        gdf = run_transmission.run(config_file="config.toml", connection_df=connection_df)
        assert len(gdf) == 1
        assert gdf["start_id"].iloc[0] == "bus_1"

    def test_run_with_config_dict_matches_config_file(self, example_data_dir, monkeypatch):
        import tomli

        monkeypatch.chdir(example_data_dir)
        with open("config.toml", "rb") as f:
            config_dict = tomli.load(f)
        connection_df = pd.read_csv("connections.csv").head(1)

        gdf_from_dict = run_transmission.run(config_dict=config_dict, connection_df=connection_df)
        gdf_from_file = run_transmission.run(
            config_file="config.toml", connection_df=connection_df
        )

        assert gdf_from_dict["thous_usd"].iloc[0] == pytest.approx(
            gdf_from_file["thous_usd"].iloc[0]
        )
        assert gdf_from_dict["length_km"].iloc[0] == pytest.approx(
            gdf_from_file["length_km"].iloc[0]
        )

    def test_full_run_with_same_start_and_goal(self, example_data_dir, monkeypatch):
        # end-to-end (not just route_single_connection) check of the
        # start-equals-goal edge case documented in the User Guide: cost
        # should be 0 and geometry should be missing, without raising.
        monkeypatch.chdir(example_data_dir)
        connection_df = pd.DataFrame([{
            "start_id": "bus_1", "start_lat": 37.6397, "start_lon": -79.9538,
            "goal_id": "bus_1_dup", "goal_lat": 37.6397, "goal_lon": -79.9538,
            "line_type": "single_circuit_230kv", "conductor": "acss", "structure": "tubular_steel",
        }])
        gdf = run_transmission.run(config_file="config.toml", connection_df=connection_df)

        assert gdf["thous_usd"].iloc[0] == 0
        assert gdf["geometry"].iloc[0] is None

    def test_full_run_with_unroutable_connection_does_not_block_others(
        self, example_data_dir, monkeypatch
    ):
        # end-to-end check of the unroutable-connection edge case documented
        # in the User Guide: one unroutable connection (goal made
        # unreachable by patching the template raster to add a hard
        # barrier) should come back with NaN cost/geometry, without
        # preventing a second, perfectly normal connection in the same
        # batch from routing successfully.
        import shutil

        import numpy as np
        import rasterio

        monkeypatch.chdir(example_data_dir)

        # build a modified copy of the exclusion raster with a wall added
        # that isolates the bus_1->bus_2 route, leaving bus_3->bus_4 (a
        # different part of the grid) untouched.
        blocked_path = "exclusion_areas_blocked.tif"
        shutil.copy("exclusion_areas.tif", blocked_path)
        with rasterio.open(blocked_path, "r+") as src:
            data = src.read(1)
            # rows 40-50 sit strictly between bus_1's start and goal grid
            # cells in this sample raster, isolating that route, while
            # staying clear of bus_3/bus_4's part of the grid (rows 1-27)
            # -- verified geometrically with handle_coordinates before
            # writing this test.
            data[40:50, :] = 1  # mark these rows as excluded
            src.write(data, 1)

        try:
            import tomli

            with open("config.toml", "rb") as f:
                config_dict = tomli.load(f)
            config_dict["layers"]["exclusion_areas"]["file_path"] = blocked_path
            config_dict["run_settings"]["template_grid_path"] = blocked_path

            connection_df = pd.read_csv("connections.csv")
            connection_df = connection_df[
                connection_df["start_id"].isin(["bus_1", "bus_3"])
            ]

            gdf = run_transmission.run(config_dict=config_dict, connection_df=connection_df)

            unroutable_row = gdf[gdf["start_id"] == "bus_1"].iloc[0]
            other_row = gdf[gdf["start_id"] == "bus_3"].iloc[0]

            assert np.isnan(unroutable_row["thous_usd"])
            assert unroutable_row["geometry"] is None
            # the other connection in the same batch should still route
            # normally despite the first one failing
            assert other_row["thous_usd"] > 0
            assert other_row["geometry"] is not None
        finally:
            os.remove(blocked_path)

    def test_out_of_bounds_coordinate_raises_for_whole_batch(
        self, example_data_dir, monkeypatch
    ):
        # end-to-end check of the out-of-bounds edge case documented in the
        # User Guide: a single out-of-bounds connection raises ValueError
        # and interrupts the entire run(), rather than being skipped.
        monkeypatch.chdir(example_data_dir)
        connection_df = pd.read_csv("connections.csv")
        connection_df.loc[0, "start_lat"] = 0.0
        connection_df.loc[0, "start_lon"] = 0.0

        with pytest.raises(ValueError):
            run_transmission.run(config_file="config.toml", connection_df=connection_df)

    def test_log_file_is_written(self, example_data_dir, monkeypatch, tmp_path):
        import logging

        monkeypatch.chdir(example_data_dir)
        log_path = str(tmp_path / "test_run.log")
        connection_df = pd.read_csv("connections.csv").head(1)

        # logging.basicConfig() is a no-op if the root logger already has
        # handlers attached (e.g. from pytest's own log-capture plugin, or
        # a previous test in this same process) -- reset first so run()'s
        # internal basicConfig() call actually takes effect here.
        root_logger = logging.getLogger()
        saved_handlers = root_logger.handlers[:]
        root_logger.handlers = []
        try:
            run_transmission.run(
                config_file="config.toml", connection_df=connection_df, log_file=log_path,
            )
        finally:
            root_logger.handlers = saved_handlers

        assert os.path.exists(log_path)
        with open(log_path) as f:
            contents = f.read()
        assert "Logging started." in contents

    def test_cli_entrypoint_writes_shapefile(self, example_data_dir, tmp_path):
        # exercises the `python -m geopath.run_transmission config output`
        # command-line entrypoint end-to-end.
        import subprocess
        import sys

        output_path = str(tmp_path / "cli_routes.shp")
        result = subprocess.run(
            [sys.executable, "-m", "geopath.run_transmission", "config.toml", output_path],
            cwd=example_data_dir, capture_output=True, text=True, timeout=60,
        )
        assert result.returncode == 0, result.stderr
        assert os.path.exists(output_path)
        gdf = gpd.read_file(output_path)
        assert len(gdf) == 3


@pytest.mark.integration
class TestRunWithCoordListOnly:
    """
    End-to-end tests for the no-configuration, coordinates-only routing
    mode (straight-line routing at a default line cost). Requires the
    gdal_rasterize CLI tool (used internally by
    build_grid_layers.build_empty_navigation_grid).
    """

    def test_routes_single_coordinate_pair(self):
        import shutil

        if shutil.which("gdal_rasterize") is None:
            pytest.skip("gdal_rasterize CLI tool not available")

        coord_list = [[37.6397, -79.9538, 37.5463, -80.3449]]
        gdf = run_transmission.run(coord_list=coord_list)

        assert len(gdf) == 1
        assert gdf["thous_usd"].iloc[0] > 0
        assert gdf["length_km"].iloc[0] > 0

    def test_raises_without_any_input(self):
        with pytest.raises(ValueError):
            run_transmission.run()
