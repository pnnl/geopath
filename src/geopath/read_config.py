import os
from . import utils


def get_config(
        config_file: str
        ) -> dict:
    """Validate the toml config file.

    Validates and retrieves toml configuration file from path. If path is invalid or no file is provided,
    errors are raised.

    Args:
        config_file: path to toml configuration file.

    Returns:
        A nested dict of configuration settings:

    Raises:
        AttributeError: Raises an AttributeError if no path is provided.
        FileNotFoundError: Raises a FileNotFoundError if no file is found at the path provided.

    Examples:
        >>> from geopath import read_config
        >>> config = read_config.get_config("config.toml")
        >>> config["run_settings"]["input_file"]
        'connections.csv'
        >>> sorted(config["line_settings"])
        ['single_circuit_230kv', 'single_circuit_500kv', 'single_circuit_69kv']
    """

    # if no config file is passed
    if config_file is None:
        msg = "Config file must be passed as an argument using:  config_file='<path to config.toml'>"
        raise AttributeError(msg)

    # check that path exists
    if os.path.isfile(config_file):
        return utils.load_config(config_file)

    else:
        msg = f"""Config file not found for path:  {config_file}."""
        raise FileNotFoundError(msg)


