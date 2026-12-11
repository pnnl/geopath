import geopandas as gpd

def lat_lon_to_geo_x_y_coordinates(
        lon:float, 
        lat:float, 
        initial_crs:str='EPSG:4326',
        target_crs:str='ESRI:102003' 
                               ) -> tuple:
    """
    Converts latitude and longitude coordinates to geo-referenced x and y coordinates.

    Args:
        lon: longitude
        lat: latitude
        initial_crs: coordinate reference system of input lat/long, default is 'EPSG:4326' (WGS 84)
        target_crs: coordinate reference system of output x/y coordinates, default is 'ESRI:102003' (Albers Equal Area Conic)

    Returns:
        tuple of x and y coordinates in target crs

    Examples:
        >>> from geopath import handle_coordinates
        >>> x, y = handle_coordinates.lat_lon_to_geo_x_y_coordinates(-121.69, 45.36)
        >>> round(x), round(y)
        (-1987671, 1149286)
    """

    # create geometry & reproject to target crs
    geometry = gpd.points_from_xy([lon], [lat], crs=initial_crs).to_crs(target_crs)

    # extract x and y coordinates
    xcoord = geometry.x[0]
    ycoord = geometry.y[0]

    return xcoord, ycoord


def get_non_geometric_x_y_coord(
        xcoord: float, 
        ycoord: float,
        grid_transform, 
        grid_width, 
        grid_height) -> tuple:
    """
    Converts geographic coordinates to raster row and column indices.

    Geo-referenced x,y coordinates are converted to grid row and column indices by 
    applying the inverse of the affine transformation from the raster.
    The inverse of the affine transformation effectively reverses the scaling, rotation,
    and translation operations of the geo-referenced coordinates.

    Args:
        xcoord: geo-referenced x coordinate
        ycoord: geo-referenced y coordinate
        grid_width: width of grid
        grid_height: height of grid
        grid_transform: affine transformation of raster
    
    Returns:
        tuple of row and column indices
    
    Raises:
        ValueError: Raises a ValueError if coordinates are out of grid bounds
    
    """

    # Convert geographic coordinates (x, y) to row, col indices
    col, row = ~grid_transform * (xcoord, ycoord)  # Inverse of the affine transform

    # Convert to integer indices
    col = int(col)
    row = int(row)

    # Make sure the coordinates are within bounds for the raster
    if 0 <= row < grid_height and 0 <= col < grid_width:
        return (row, col)
    else:
        raise ValueError("Input coordinates are out of bounds.")
    

def get_start_goal_coord(start_lat: float,
                         start_lon: float,
                         goal_lat: float,
                         goal_lon: float,
                         grid_transform, 
                        grid_width, 
                        grid_height) -> tuple:
    """
    Get the start and goal grid cell coordinates.

    The start and goal coordinates are converted from latitude and longitude to geo-referenced x and y coordinates.
    The geo-referenced x and y coordinates are then converted to grid cell row and column indices.

    Args:
        start_lat: latitude of the starting point
        start_lon: longitude of the starting point
        goal_lat: latitude of the goal point
        goal_lon: longitude of the goal point
        template_path: path to the template grid

    Returns:
        tuple of start and goal grid cell coordinates
    """
    
    start_xcoord, start_ycoord = lat_lon_to_geo_x_y_coordinates(start_lon, start_lat)
    goal_xcoord, goal_ycoord = lat_lon_to_geo_x_y_coordinates(goal_lon, goal_lat)

    start = get_non_geometric_x_y_coord(start_xcoord, start_ycoord, grid_transform,  grid_width,  grid_height)
    goal = get_non_geometric_x_y_coord(goal_xcoord, goal_ycoord, grid_transform,  grid_width,  grid_height)

    return start, goal
