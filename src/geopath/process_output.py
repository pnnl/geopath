from shapely.geometry import LineString
import geopandas as gpd
import pandas as pd


def transform_coordinates(path: list, 
                          grid_transform):
    """
    Transform the coordinates in the path to georeferenced coordinates.

    Args:
        path: list of coordinates in the path.
        template_path: path to the template raster file.

    Returns:
        geo_coords: list of georeferenced coordinates in the path.
    """
    geo_coords = [(grid_transform * (col, row)) for row, col in path]
    return geo_coords


def create_path_geometry(path:list, 
                         grid_transform, 
                         ):
    """
    Create a line geometry from the coordinates in the path.

    Args:
        path: list of coordinates in the path.
        template_path: path to the template raster file.
        crs: coordinate reference system of the line geometry, default is 'ESRI:102003' (Albers Equal Area Conic).
    Returns:
        line_gdf: geopandas GeoDataFrame with a line geometry.
    
    """

    # transform the coordinates in the path to georeferenced coordinates
    geo_coords = transform_coordinates(path, grid_transform)

    # create a line geometry from the coordinates
    line_geometry = LineString(geo_coords)

    return line_geometry


def create_geodataframe(output_dict:dict,
                        crs:str="ESRI:102003"):
    """
    Create a geopandas GeoDataFrame from the output dictionary.

    Args:
        output_dict: dictionary with output values.
        crs: coordinate reference system of the GeoDataFrame, default is 'ESRI:102003' (Albers Equal Area Conic).

    Returns:
        gdf: geopandas GeoDataFrame with line geometries for each path.
    """
    # convert dictionary to dataframe
    output_dict = pd.DataFrame(output_dict).T

    # create a geopandas GeoDataFrame from the output dictionary
    gdf = gpd.GeoDataFrame(output_dict, geometry='geometry', crs=crs)

    return gdf


def get_line_length_meters(line_gdf):
    """
    Get the length of the line geometry in meters.

    Args:
        line_gdf: geopandas GeoDataFrame with a line geometry.

    Returns:
        length: length of the line geometry in meters.

    """
    return round(line_gdf.geometry[0].length, 2)

