import tomli

def load_config(filepath:str) -> dict:
    """
    Load and merge TOML configuration files.

    This function loads configuration settings from a user-specified TOML file 
    and returns them as a dictionary.

    Args:
        filepath (str): The path to the user-specified TOML configuration file.

    Returns:
        dict: A dictionary containing the configuration settings

    Examples:
        >>> from geopath import utils
        >>> config = utils.load_config("config.toml")
        >>> sorted(config.keys())
        ['layers', 'line_settings', 'run_settings']
    """
    with open(filepath, mode='rb') as f:
        inputs = tomli.load(f)
    
    return inputs