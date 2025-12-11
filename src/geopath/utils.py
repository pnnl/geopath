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
    """
    with open(filepath, mode='rb') as f:
        inputs = tomli.load(f)
    
    return inputs