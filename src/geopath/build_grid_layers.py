import rasterio
import numpy as np
import geopandas as gpd
import pandas as pd
from shapely.geometry import Point
import tempfile

import os

def organize_layers(
        layer_dict: dict
        ) -> dict:
    """
    Organize the layers into dictionaries based on layer type.

    Args:
        layer_dict: dictionary of layer information.

    Returns:
        Dictionaries of layers organized by type.

    Raises:
        ValueError: Raises a ValueError if the layer type is not supported.

    """

    multiplier_layers = {}
    mapped_multiplier_layers = {}
    row_layers = {}
    mapped_row_layers = {}
    direct_layers = {}
    mapped_direct_layers = {}
    override_multiplier_layers = {}
    override_mapped_multiplier_layers = {}

    for layer in layer_dict:

        # get layer information
        layer_type = layer_dict[layer]['type']
        layer_path = layer_dict[layer]['file_path']
        value_map = layer_dict[layer]['value_map'] if 'value_map' in layer_dict[layer] else None

        if layer_type == 'exclusion':
            pass

        elif layer_type == 'multiplier':
            multiplier_layers.update({layer: {'file_path': layer_path}})
        
        elif layer_type == 'mapped_multiplier':
            mapped_multiplier_layers.update({layer: {'file_path': layer_path, 
                                                     'value_map': value_map}})
            
        elif layer_type == 'row':
            row_layers.update({layer: {'file_path': layer_path}})
        
        elif layer_type == 'mapped_row':
            mapped_row_layers.update({layer: {'file_path': layer_path,
                                              'value_map': value_map}})
            
        elif layer_type == 'direct':
            direct_layers.update({layer: {'file_path': layer_path}})

        elif layer_type == 'mapped_direct':
            mapped_direct_layers.update({layer: {'file_path': layer_path,
                                                 'value_map': value_map}})
            
        elif layer_type == 'override_multiplier':
            override_multiplier_layers.update({layer: {'file_path': layer_path}})
        
        elif layer_type == 'override_mapped_multiplier':
            override_mapped_multiplier_layers.update({layer: {'file_path': layer_path, 
                                                     'value_map': value_map}})      
        
        else: 
            m = f"'{layer_type}' is not a supported layer type."
            raise ValueError(m)
        
    return multiplier_layers, mapped_multiplier_layers, row_layers, mapped_row_layers, direct_layers, mapped_direct_layers, override_multiplier_layers, override_mapped_multiplier_layers


def build_cost_grids(layers: dict, 
                mapped_layers: dict) -> list:
    
    """
    Build a list of grids based on the layer and mapped layers.

    Args:
        layers: dictionary of multiplier layers.
        mapped_layers: dictionary of mapped layers.

    Returns:
        A list of grids.
            
        """
    
    grid_list = []

    # layers that multiplier values
    for layer in mapped_layers:
        
        layer_path = mapped_layers[layer]['file_path']
        value_map = mapped_layers[layer]['value_map']

        with rasterio.open(layer_path) as src:

            # read in cost multiplier layer
            layer_array = src.read(1)

            # determine cost array based on mapping, default to the max value to capture above mapped values
            max_key = max(value_map.keys())
            mapped_layer_array = np.full_like(layer_array, value_map[str(max_key)], dtype=float)
        
            for key, val in value_map.items():
                mapped_layer_array[layer_array == int(key)] = val 
        
            #show(mapped_layer_array)
        grid_list.append(mapped_layer_array)

    # layers that have direct values
    for layer in layers:

        layer_path = layers[layer]['file_path']

        with rasterio.open(layer_path) as src:

            # read in cost multiplier layer
            layer_array = src.read(1)

        grid_list.append(layer_array)

    return grid_list


def build_cost_grid_lists(layer_dict:dict) -> tuple:
    """
    Build a list of cost grids based on the config file.

    Args:
        layer_dict: dictionary of layer information.

    Returns:
        A tuple of lists of cost grids.

    """
    # organize the layers by type
    multiplier_layers, mapped_multiplier_layers, row_layers, mapped_row_layers, direct_layers, mapped_direct_layers, override_multiplier_layers, override_mapped_multiplier_layers = organize_layers(layer_dict)

    # multiplier layers
    multiplier_grid_list = build_cost_grids(layers= multiplier_layers, mapped_layers= mapped_multiplier_layers)
    
    # row layers
    row_grid_list = build_cost_grids(layers= row_layers, mapped_layers= mapped_row_layers)

    # direct cost layers
    direct_grid_list = build_cost_grids(layers= direct_layers, mapped_layers= mapped_direct_layers)

    # override multiplier layers
    override_grid_list = build_cost_grids(layers= override_multiplier_layers, mapped_layers=override_mapped_multiplier_layers)

    return multiplier_grid_list, row_grid_list, direct_grid_list, override_grid_list


def get_template_grid(template_path: str) -> np.ndarray:
    """
    Get the template grid from the config file.

    Args:
        config_file: path to configuration file.

    Returns:
    
        A numpy array of the template grid.
    
    """
    with rasterio.open(template_path) as src:

        layer_array = src.read(1)
        template_array = np.zeros_like(layer_array)

    return template_array


def build_navigation_grid(layer_dict:dict, template_path:str) -> np.ndarray:
    """
    Build a navigation grid based on exclusion layers or template.

    The navigation grid is the grid space that the routing algorithm moves through. 
    It is a binary grid where 0 is navigable and -1 is not navigable. This function reads
    in all exclusion layers and combines them into a single array. If there are no exclusion
    layers, the template grid is used.

    Args:
        layer_dict: dictionary of layer information.

    Returns:
        A numpy array of the navigation grid.

    Examples:
        >>> from geopath import read_config, build_grid_layers
        >>> config = read_config.get_config("config.toml")
        >>> navigation_grid, transform, width, height = build_grid_layers.build_navigation_grid(
        ...     layer_dict=config["layers"],
        ...     template_path=config["run_settings"]["template_grid_path"],
        ... )
        >>> navigation_grid.shape == (height, width)
        True
    """

    # get dictionary of exlusion layers
    exclusion_layers = {layer: layer_dict[layer] for layer in layer_dict if layer_dict[layer]['type'] == 'exclusion'}

    # if there are no exclusion layers, use the template grid
    if len(exclusion_layers) == 0:
        if template_path is None:
            raise ValueError('Must provide at least one exclusion layer or a template grid must be specified in run settings.')
        else:
            with rasterio.open(template_path) as src:
                grid_transform = src.transform
                grid_width = src.width
                grid_height = src.height
                template_array = src.read(1)
                navigation_grid = np.zeros_like(template_array)
    else:

        # combine all exclusions into a single array
        for index, layer in enumerate(exclusion_layers):
            layer_path = exclusion_layers[layer]['file_path']

            with rasterio.open(layer_path) as src:

                # Get the affine transformation and raster dimensions
                grid_transform = src.transform 
                grid_width = src.width
                grid_height = src.height

                layer_array = src.read(1)

                if index == 0:
                    exclusion_array = layer_array
                else:
                    exclusion_array += layer_array

        # set exclusion values to -1 and all other values to 0
        navigation_grid = np.where(exclusion_array > 0, -1, 0)

    return navigation_grid, grid_transform, grid_width, grid_height


def build_empty_navigation_grid(coord_list:list) -> np.ndarray:

    """
    Build an empty navigation grid based on the envelope of provided coordinates when no layers are provided.

    Args:
        coord_list: list of coordinates.

    Returns:
        A numpy array of the navigation grid.

    """

    coordinates=[]
    for l in coord_list:
        coordinates.append([l[0], l[1]])
        coordinates.append([l[2], l[3]])

    # Create a Pandas DataFrame from the coordinates
    df = pd.DataFrame(coordinates, columns=['Latitude', 'Longitude'])

    # # Create Point objects from the Longitude and Latitude columns
    df['geometry'] = df.apply(lambda row: Point(row['Longitude'], row['Latitude']), axis=1)

    # # Create the GeoDataFrame
    gdf = gpd.GeoDataFrame(df, geometry='geometry', crs="EPSG:4326")
    gdf.to_crs('ESRI:102003', inplace=True)

    # dissolve and get the envelope of all points
    gdf = gdf.dissolve()
    gdf.geometry = gdf.geometry.envelope
    gdf['value'] = 1

    # save the navigation grid to a temporary file
    with tempfile.TemporaryDirectory() as tmpdirname:
        temp_file_path = os.path.join(tmpdirname, "tmp.shp")
        gdf.to_file(temp_file_path)
        
        # rasterize the temp file
        temp_raster_file_path = os.path.join(tmpdirname, "tmp.tif")
        gdal_cmd = f"gdal_rasterize -a value -a_nodata 0 -co COMPRESS=DEFLATE -tr 1000 1000 {temp_file_path} {temp_raster_file_path}"
        os.system(gdal_cmd)

        # read in the rasterized file
        with rasterio.open(temp_raster_file_path) as src:
            tmp_array = src.read(1)

            # fill with zeroes
            navigation_grid = np.zeros_like(tmp_array)

            # Get the affine transformation and raster dimensions
            grid_transform = src.transform 

            # get raster dimensions
            grid_width = src.width
            grid_height = src.height

    return navigation_grid, grid_transform, grid_width, grid_height