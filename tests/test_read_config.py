import pytest

from geopath import read_config


class TestGetConfig:
    def test_loads_real_sample_config(self, example_data_dir, monkeypatch):
        monkeypatch.chdir(example_data_dir)
        config = read_config.get_config("config.toml")

        assert config["run_settings"]["input_file"] == "connections.csv"
        assert "layers" in config
        assert "line_settings" in config

    def test_line_settings_contains_expected_types(self, example_config):
        assert sorted(example_config["line_settings"]) == [
            "single_circuit_230kv",
            "single_circuit_500kv",
            "single_circuit_69kv",
        ]

    def test_layers_contains_all_expected_layer_types(self, example_config):
        layer_types = {
            layer["type"] for layer in example_config["layers"].values()
        }
        assert layer_types == {
            "row",
            "mapped_multiplier",
            "exclusion",
            "override_mapped_multiplier",
        }

    def test_none_config_file_raises_attribute_error(self):
        with pytest.raises(AttributeError):
            read_config.get_config(None)

    def test_missing_file_raises_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            read_config.get_config("this_file_does_not_exist.toml")
