"""
Shared pytest fixtures for the geopath test suite.

Most fixtures point at the small sample dataset bundled at
``example_data/`` (repo root) -- the same data used by the quickstart
notebook. It is a real, working ``geopath`` configuration (not a mock),
clipped to a tiny Appalachian-mountains window so tests run in seconds.
"""

import os

import pytest


@pytest.fixture(scope="session")
def example_data_dir() -> str:
    """Absolute path to the repo's bundled sample data directory."""
    tests_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(tests_dir)
    path = os.path.join(repo_root, "example_data")
    assert os.path.isdir(path), f"example_data directory not found at {path}"
    return path


@pytest.fixture()
def example_config_path(example_data_dir) -> str:
    """Path to the sample config.toml."""
    return os.path.join(example_data_dir, "config.toml")


@pytest.fixture()
def example_connections_path(example_data_dir) -> str:
    """Path to the sample connections.csv."""
    return os.path.join(example_data_dir, "connections.csv")


@pytest.fixture()
def example_config(example_data_dir, monkeypatch) -> dict:
    """
    Load the sample config.toml via geopath.read_config, with the working
    directory set to example_data/ so the config's relative raster/CSV
    paths resolve correctly.
    """
    from geopath import read_config

    monkeypatch.chdir(example_data_dir)
    return read_config.get_config("config.toml")


@pytest.fixture()
def example_template_path(example_data_dir) -> str:
    """Path to a sample raster usable as a navigation-grid template."""
    return os.path.join(example_data_dir, "exclusion_areas.tif")


@pytest.fixture()
def example_grid_setup(example_config):
    """
    Build the full set of cost/navigation grids from the sample config, as
    ``run_transmission.run()`` would internally -- useful for testing
    ``route_single_connection`` directly without going through the full
    parallelized ``run()`` pipeline.
    """
    from geopath import build_grid_layers

    layers = example_config["layers"]
    template_path = example_config["run_settings"]["template_grid_path"]

    multiplier_grid_list, row_grid_list, direct_grid_list, override_grid_list = (
        build_grid_layers.build_cost_grid_lists(layers)
    )
    navigation_grid, grid_transform, grid_width, grid_height = (
        build_grid_layers.build_navigation_grid(
            layer_dict=layers, template_path=template_path
        )
    )

    return {
        "line_settings": example_config["line_settings"],
        "multiplier_grid_list": multiplier_grid_list,
        "row_grid_list": row_grid_list,
        "direct_grid_list": direct_grid_list,
        "override_grid_list": override_grid_list,
        "navigation_grid": navigation_grid,
        "grid_transform": grid_transform,
        "grid_width": grid_width,
        "grid_height": grid_height,
    }
