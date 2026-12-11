import pytest

from geopath import utils


class TestLoadConfig:
    def test_loads_real_sample_config(self, example_config_path, example_data_dir, monkeypatch):
        monkeypatch.chdir(example_data_dir)
        config = utils.load_config("config.toml")
        assert sorted(config.keys()) == ["layers", "line_settings", "run_settings"]

    def test_returns_dict(self, example_data_dir, monkeypatch):
        monkeypatch.chdir(example_data_dir)
        config = utils.load_config("config.toml")
        assert isinstance(config, dict)

    def test_missing_file_raises(self):
        with pytest.raises(FileNotFoundError):
            utils.load_config("this_file_does_not_exist.toml")

    def test_line_setting_values_are_correct_types(self, example_data_dir, monkeypatch):
        monkeypatch.chdir(example_data_dir)
        config = utils.load_config("config.toml")
        line_settings = config["line_settings"]["single_circuit_230kv"]
        assert isinstance(line_settings["base_cost_dollars_per_km"], (int, float))
        assert isinstance(line_settings["row_width_meters"], (int, float))
