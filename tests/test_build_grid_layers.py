import shutil

import numpy as np
import pytest

from geopath import build_grid_layers


class TestOrganizeLayers:
    def test_splits_layers_by_type(self, example_config):
        layers = example_config["layers"]
        (
            multiplier_layers,
            mapped_multiplier_layers,
            row_layers,
            mapped_row_layers,
            direct_layers,
            mapped_direct_layers,
            override_multiplier_layers,
            override_mapped_multiplier_layers,
        ) = build_grid_layers.organize_layers(layers)

        assert sorted(mapped_multiplier_layers) == [
            "environment_class", "land_cover", "slope",
        ]
        assert list(row_layers) == ["row_cost"]
        assert list(override_mapped_multiplier_layers) == ["existing_transmission"]
        # exclusion layers are intentionally dropped by organize_layers
        # (handled separately by build_navigation_grid)
        assert multiplier_layers == {}
        assert mapped_row_layers == {}
        assert direct_layers == {}
        assert mapped_direct_layers == {}
        assert override_multiplier_layers == {}

    def test_unsupported_layer_type_raises_value_error(self):
        bad_layers = {
            "bad_layer": {"type": "not_a_real_type", "file_path": "x.tif"}
        }
        with pytest.raises(ValueError):
            build_grid_layers.organize_layers(bad_layers)


class TestBuildCostGridLists:
    def test_returns_four_lists(self, example_config):
        layers = example_config["layers"]
        multiplier_grid_list, row_grid_list, direct_grid_list, override_grid_list = (
            build_grid_layers.build_cost_grid_lists(layers)
        )
        assert len(multiplier_grid_list) == 3  # slope, land_cover, environment_class
        assert len(row_grid_list) == 1  # row_cost
        assert len(direct_grid_list) == 0
        assert len(override_grid_list) == 1  # existing_transmission

    def test_grids_are_numpy_arrays_with_consistent_shape(self, example_config):
        layers = example_config["layers"]
        multiplier_grid_list, row_grid_list, _, override_grid_list = (
            build_grid_layers.build_cost_grid_lists(layers)
        )
        shapes = {g.shape for g in multiplier_grid_list + row_grid_list + override_grid_list}
        assert len(shapes) == 1  # all grids share the same raster shape


class TestGetTemplateGrid:
    def test_returns_zero_array_matching_raster_shape(self, example_template_path):
        import rasterio

        with rasterio.open(example_template_path) as src:
            expected_shape = src.shape

        template_array = build_grid_layers.get_template_grid(example_template_path)
        assert template_array.shape == expected_shape
        assert (template_array == 0).all()


class TestBuildNavigationGrid:
    def test_exclusion_layers_produce_binary_grid(self, example_config):
        layers = example_config["layers"]
        template_path = example_config["run_settings"]["template_grid_path"]

        navigation_grid, transform, width, height = build_grid_layers.build_navigation_grid(
            layer_dict=layers, template_path=template_path,
        )
        assert set(np.unique(navigation_grid).tolist()) <= {-1, 0}
        assert navigation_grid.shape == (height, width)

    def test_some_cells_are_excluded(self, example_config):
        # the sample Appalachian dataset was specifically chosen to have
        # several real exclusion zones -- verify at least one is present.
        layers = example_config["layers"]
        template_path = example_config["run_settings"]["template_grid_path"]
        navigation_grid, _, _, _ = build_grid_layers.build_navigation_grid(
            layer_dict=layers, template_path=template_path,
        )
        assert (navigation_grid == -1).sum() > 0

    def test_no_exclusion_layers_falls_back_to_template(self, example_config):
        layers = {
            name: info
            for name, info in example_config["layers"].items()
            if info["type"] != "exclusion"
        }
        template_path = example_config["run_settings"]["template_grid_path"]

        navigation_grid, _, _, _ = build_grid_layers.build_navigation_grid(
            layer_dict=layers, template_path=template_path,
        )
        # with no exclusion layers, every cell should be navigable
        assert (navigation_grid == 0).all()

    def test_no_exclusion_and_no_template_raises(self, example_config):
        layers = {
            name: info
            for name, info in example_config["layers"].items()
            if info["type"] != "exclusion"
        }
        with pytest.raises(ValueError):
            build_grid_layers.build_navigation_grid(layer_dict=layers, template_path=None)


@pytest.mark.skipif(
    shutil.which("gdal_rasterize") is None,
    reason="build_empty_navigation_grid shells out to the gdal_rasterize CLI tool",
)
class TestBuildEmptyNavigationGrid:
    def test_builds_grid_from_coordinate_envelope(self):
        coord_list = [[37.6397, -79.9538, 37.5463, -80.3449]]
        navigation_grid, transform, width, height = build_grid_layers.build_empty_navigation_grid(
            coord_list
        )
        assert navigation_grid.shape == (height, width)
        # an empty navigation grid (no exclusions/layers at all) should be
        # fully navigable
        assert (navigation_grid == 0).all()

    def test_multiple_coordinate_pairs_produce_larger_envelope(self):
        small = build_grid_layers.build_empty_navigation_grid(
            [[37.6397, -79.9538, 37.5463, -80.3449]]
        )
        large = build_grid_layers.build_empty_navigation_grid(
            [[37.6397, -79.9538, 37.5463, -80.3449], [38.5, -82.0, 36.0, -78.0]]
        )
        small_grid = small[0]
        large_grid = large[0]
        assert large_grid.size >= small_grid.size
