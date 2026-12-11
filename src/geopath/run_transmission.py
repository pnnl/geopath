from . import routing
from . import build_grid_layers
from . import handle_coordinates
from . import process_output
from . import read_config
import pandas as pd
import geopandas as gpd
import argparse
import numpy as np
from tqdm import tqdm
from joblib import Parallel, delayed
import multiprocessing

import logging

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError

def get_default_line_settings()->dict:
    """
    Get the default line settings for the transmission line types. Settings that are used if list of
    coordinates is provided rather than configuration file.

    Returns:
        line_settings: dictionary of line settings.

    """

    line_settings = {'single_circuit_230kv': {'base_cost_dollars_per_km': 636492,
                    'afudc_overhead_cost_fraction': 0.175,
                    'acsr_multiplier': 1.0,
                    'acss_multiplier': 1.0,
                    'htls_multiplier': 1.0,
                    'lattice_multiplier': 0.9,
                    'tubular_steel_multiplier': 1.0,
                    'row_width_meters': 38}}

    return line_settings


def build_connection_dict(connection_file=None, connection_df=None)->dict:
    """
    Build a dictionary of connection runs from the connection file.

    Args:
        connection_file: path to the connection file.
        connection_df: optional dataframe of connections. If provided, will be used instead of reading from csv file.

    Returns:
        connection_dict: dictionary of connection runs and parameters for routing.

    """
    if connection_df is None:
        # read connection csv file
        df = pd.read_csv(connection_file)

    else:
        # use the provided dataframe
        df = connection_df

    # create a unique id for each connection run from the row index
    df = df.reset_index(names='run_id')

    # create a dictionary of connection runs and parameters for routing
    connection_dict = df.to_dict(orient='index')

    return connection_dict


def get_run_line_settings(line_type: str, 
                          line_settings: dict, 
                          conductor_type: str, 
                          structure_type: str)->tuple:
    """
    Get the initial cost, multipliers, and row width for the line type.
    
    Args:
        line_type: type of transmission line.
        line_settings: dictionary of line settings.
        conductor_type: type of conductor.
        structure_type: type of structure.
        
    Returns:    
        initial_cost: initial cost of the line type.
        conductor_multiplier: multiplier for the conductor type.
        structure_multiplier: multiplier for the structure type.
        row_width_meters: width of the right-of-way in meters.
        """    

    initial_cost = line_settings[line_type]['base_cost_dollars_per_km']

    conductor_multiplier = line_settings[line_type][conductor_type]
    structure_multiplier = line_settings[line_type][structure_type]
    row_width_meters = line_settings[line_type]['row_width_meters']

    return initial_cost, conductor_multiplier, structure_multiplier, row_width_meters


def get_baseline_transmission_cost(initial_cost, conductor_multiplier, structure_multiplier):
    """
    Calculate the initial transmission cost in $/km based on line cost, conductor, and structure multipliers.

    Args:
        initial_cost: initial cost of the line type.
        conductor_multiplier: multiplier for the conductor type.
        structure_multiplier: multiplier for the structure type.

    Returns:
        transmission_cost_km: baseline transmission cost in $/km
    """
    return initial_cost * conductor_multiplier * structure_multiplier


def route_single_connection(run_id, run_dict, line_settings, 
                          multiplier_grid_list, row_grid_list, 
                          direct_grid_list, override_grid_list,
                          navigation_grid, grid_transform, 
                          grid_width, grid_height, verbose=False, warn_after_seconds: float | None = None):
    """Route a single connection - this will be parallelized"""
    
    # Extract connection parameters
    start_lat = run_dict['start_lat']
    start_lon = run_dict['start_lon']
    goal_lat = run_dict['goal_lat']
    goal_lon = run_dict['goal_lon']
    
    # Get start_id and goal_id for tracking
    start_id = run_dict.get('start_id', f'start_{run_id}')
    goal_id = run_dict.get('goal_id', f'goal_{run_id}')
    
    # Show which route is being processed in this parallel process (if verbose)
    if verbose:
        process_name = multiprocessing.current_process().name
        print(f"[{process_name}] Processing route {run_id}: {start_id} → {goal_id}")
    
    line_type = run_dict['line_type']
    conductor_type = run_dict['conductor'] + '_multiplier'
    structure_type = run_dict['structure'] + '_multiplier'
    
    # Get line settings and calculate costs
    initial_cost, conductor_multiplier, structure_multiplier, row_width_meters = get_run_line_settings(
        line_type, line_settings, conductor_type, structure_type)
    
    transmission_cost_km = get_baseline_transmission_cost(
        initial_cost, conductor_multiplier, structure_multiplier)
    
    # Get coordinates and validate
    start, goal = handle_coordinates.get_start_goal_coord(
        start_lat, start_lon, goal_lat, goal_lon, 
        grid_transform=grid_transform, grid_width=grid_width, grid_height=grid_height)
    
    routing.validate_coord(coord=start, coord_type='start', navigation_grid=navigation_grid)
    routing.validate_coord(coord=goal, coord_type='goal', navigation_grid=navigation_grid)
    
    # Route the transmission line
    # If warn_after_seconds is set, monitor for long-running routes and print a warning
    def _do_route():
        return routing.determine_path(
            start, goal, navigation_grid, transmission_cost_km, 
            row_width_meters, multiplier_grid_list, row_grid_list, 
            direct_grid_list, override_grid_list)

    if (warn_after_seconds is not None) and (warn_after_seconds > 0):
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_do_route)
            try:
                path, g_score = future.result(timeout=warn_after_seconds)
            except FutureTimeoutError:
                process_name = multiprocessing.current_process().name
                print(f"[{process_name}] Taking longer than {warn_after_seconds}s: route {run_id}: {start_id} → {goal_id}", flush=True)
                # Now wait for completion without further timeouts
                path, g_score = future.result()
    else:
        path, g_score = _do_route()
    
    # Process results
    if len(path) > 1:
        line_cost = round(g_score[list(g_score)[-1]] / 1000, 2)
        line_geometry = process_output.create_path_geometry(path, grid_transform)
        if verbose:
            process_name = multiprocessing.current_process().name
            print(f"[{process_name}] ✓ Completed route {run_id}: {start_id} → {goal_id}")
    elif len(path) == 1:
        line_cost = 0
        line_geometry = np.nan
        if verbose:
            process_name = multiprocessing.current_process().name
            print(f"[{process_name}] ✓ Completed route {run_id}: {start_id} → {goal_id} (same coordinates)")
    else:
        line_cost = np.nan
        line_geometry = np.nan
        if verbose:
            process_name = multiprocessing.current_process().name
            print(f"[{process_name}] ✗ Failed route {run_id}: {start_id} → {goal_id} (no path found)")
            logging_msg = f'No path found for route {run_id} from {start_id} ({start_lat, start_lon}) to {goal_id} ({goal_lat, goal_lon}).'
            logging.error(logging_msg)
    return run_id, {
        'thous_usd': line_cost,
        'geometry': line_geometry
    }

def run_router_parallel(connection_dict, line_settings, 
                       multiplier_grid_list, row_grid_list, 
                       direct_grid_list, override_grid_list,
                       navigation_grid, grid_transform, 
                       grid_width, grid_height, n_jobs=8, verbose=False, warn_after_seconds: float | None = None):
    """Parallel version of run_router"""
    
    print(f"Starting parallel execution with {n_jobs} jobs for {len(connection_dict)} connections")
    
    # Prepare arguments for parallel processing
    parallel_args = [
        (run_id, connection_dict[run_id], line_settings,
         multiplier_grid_list, row_grid_list, direct_grid_list, 
         override_grid_list, navigation_grid, grid_transform, 
         grid_width, grid_height, verbose, warn_after_seconds)
        for run_id in connection_dict.keys()
    ]
    
    try:
        # Run in parallel
        results = Parallel(
            n_jobs=n_jobs,
            backend='loky',
            prefer='processes',
            batch_size='auto',
            verbose=1
        )(
            delayed(route_single_connection)(*args) for args in parallel_args
        )
        
        print(f"Parallel execution completed successfully with {len(results)} results")
        
    except Exception as e:
        print(f"Parallel execution failed: {e}")
        print("Falling back to sequential processing...")
        
        # Fallback to sequential processing
        results = []
        for run_id in tqdm(connection_dict.keys(), desc="Sequential routing"):
            result = route_single_connection(
                run_id, connection_dict[run_id], line_settings,
                multiplier_grid_list, row_grid_list, direct_grid_list, 
                override_grid_list, navigation_grid, grid_transform, 
                grid_width, grid_height, verbose, warn_after_seconds
            )
            results.append(result)
    
    # Update connection_dict with results
    for run_id, result in results:
        connection_dict[run_id].update(result)
    
    return connection_dict


def create_geodataframe(output_dict:dict)->gpd.GeoDataFrame:

    """
    Create a geodataframe from the output dictionary.

    Args:
        output_dict: dictionary of connection runs with routing results.

    Returns:
        gdf: geodataframe of transmission line sitings.

    """
        
    # create a geodataframe from the output dictionary
    data = output_dict.values()
    df = pd.DataFrame.from_dict(data)

    if 'geometry' not in df.columns:
        logging_msg = f'No geometry found in output dictionary: {data}.'
        logging.error(logging_msg)
        gdf = gpd.GeoDataFrame()
    else:
    
        gdf = gpd.GeoDataFrame(df, geometry='geometry', crs='ESRI:102003')
        
        # calculate line length from geometry in km
        gdf['length_km'] = gdf['geometry'].length / 1000

        # round the length to two decimal places
        gdf['length_km'] = gdf['length_km'].round(2)

        # reproject to EPSG:4326
        gdf.to_crs(epsg=4326, inplace=True)

    return gdf


def run(config_file:str=None, 
        output_file=None, 
        coord_list=None, 
        config_dict=None, 
        connection_df=None, 
        verbose=False, 
        warn_after_seconds: float | None = None, 
        log_file: str | None = None)->gpd.GeoDataFrame:
    """
    Run the transmission line router for each connection in the connection dictionary.

    Args:
        config_file: path to the configuration file.
        output_file: path to write output geodataframe as a shapefile.
        coord_list: list of list of coordinates. Each list in the coord_list should have 4 elements:
            start_lat, start_lon, goal_lat, goal_lon in format
            [[start_lat1, start_lon1, goal_lat1, goal_lon1], [start_lat2, start_lon2, goal_lat2, goal_lon2], ...]
        config_dict: dictionary of configuration settings. Can be provided instead of a config file. Same nested structure as the config file.
        connection_df: optional dataframe of connections. If provided, will be used instead of reading from csv file.
        verbose: if True, shows detailed progress for each route being processed in parallel processes.
        warn_after_seconds: if set (>0), prints start_id and goal_id when any single route exceeds this runtime.
        log_file: path to a log file. If provided, logs will be written to this file.

    Returns:
        gdf: geodataframe of transmission line routes and parameters.

    Examples:
        Run with a configuration file and a connection CSV referenced in it,
        writing results to a shapefile::

            from geopath import run_transmission

            gdf = run_transmission.run(
                config_file="config.toml",
                output_file="routes.shp",
            )

        Run with no configuration at all -- straight-line routing at a
        default line cost, useful for quick estimates::

            from geopath import run_transmission

            coord_list = [
                [45.36, -121.69, 46.85, -121.75],  # start_lat, start_lon, goal_lat, goal_lon
            ]
            gdf = run_transmission.run(coord_list=coord_list)

        Run entirely in-memory with a configuration dictionary and a pandas
        DataFrame of connections, instead of files on disk::

            import tomli
            import pandas as pd
            from geopath import run_transmission

            with open("config.toml", "rb") as f:
                config_dict = tomli.load(f)
            connection_df = pd.read_csv("connections.csv")

            gdf = run_transmission.run(
                config_dict=config_dict, connection_df=connection_df,
            )

        See the Quickstart notebook and User Guide in the package
        documentation for a complete runnable example with sample data.

    """

    # Setup logging if log_file is provided
    if log_file is not None:
        logging.basicConfig(
            filename=log_file,
            filemode='w',
            level=logging.INFO,
            format='%(asctime)s %(levelname)s %(message)s'
        )
        logging.info("Logging started.")

    if (config_file is None) and (config_dict is None) and (coord_list is None):
        raise ValueError('Either a configuration file, configuration dictionary, or a list of coordinates must be provided.')
    
    # if only start and goal coordinates are provided
    elif (config_file is None) and (config_dict is None):

        line_settings = get_default_line_settings()

        #build navigation grid from envelope of coordinates
        navigation_grid, grid_transform, grid_width, grid_height = build_grid_layers.build_empty_navigation_grid(coord_list)

        connection_dict = {i : {'run_id': str(i),
                                'start_id': 'start_'+str(i),
                                'start_lat': coord_list[i][0],
                                'start_lon': coord_list[i][1],
                                'goal_id': 'goal_'+str(i),
                                'goal_lat': coord_list[i][2],
                                'goal_lon': coord_list[i][3],
                                'line_type': 'single_circuit_230kv',
                                'conductor': 'acsr',
                                'structure': 'tubular_steel'} for i in range(len(coord_list))}
        
        output_dict = run_router_parallel(connection_dict, line_settings, multiplier_grid_list=[], 
                                 row_grid_list=[], direct_grid_list=[], override_grid_list= [], navigation_grid=navigation_grid,
                                 grid_transform=grid_transform, grid_width=grid_width, grid_height=grid_height,
                                 n_jobs=8, verbose=verbose, warn_after_seconds=warn_after_seconds)

    # build config dictionary
    else:
        # if config file is provided
        if (config_dict is None) and (coord_list is None):
            config = read_config.get_config(config_file)

        # if config dictionary is provided
        else:
            config = config_dict

        # get the dataframe of connection points
        if connection_df is None:
            connection_dict = build_connection_dict(connection_file=config['run_settings']['input_file'])
        else:
            # convert the dataframe to a dictionary
            connection_dict = build_connection_dict(connection_df=connection_df)
        
        # get the line settings
        line_settings = config['line_settings']

        # build cost grids
        multiplier_grid_list, row_grid_list, direct_grid_list, override_grid_list = build_grid_layers.build_cost_grid_lists(config['layers'])

        # path to template grid
        template_path = config['run_settings']['template_grid_path']

        # get the navigation grid
        navigation_grid, grid_transform, grid_width, grid_height = build_grid_layers.build_navigation_grid(layer_dict=config['layers'], 
                                                                                                           template_path=template_path)

        # run router
        output_dict = run_router_parallel(connection_dict=connection_dict, 
                                 line_settings=line_settings, 
                                 multiplier_grid_list=multiplier_grid_list, 
                                 row_grid_list=row_grid_list, 
                                 direct_grid_list=direct_grid_list, 
                                 override_grid_list=override_grid_list,
                                 navigation_grid=navigation_grid,
                                 grid_transform=grid_transform, grid_width=grid_width, grid_height=grid_height,
                                 n_jobs=8, verbose=verbose, warn_after_seconds=warn_after_seconds)
    
    # create geodataframe from output
    gdf = create_geodataframe(output_dict)

    # save output
    if output_file is None:
        pass
    else:
        # check if output file is a shapefile
        if output_file.endswith('.shp'):
            gdf.to_file(output_file)
        else:
            raise ValueError('Output file must be a shapefile with .shp extension.')

    return gdf


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="")
    parser.add_argument("config", help="configuration toml file")
    parser.add_argument("output_file", help="path to write output geodataframe as a shapefile")
    parser.add_argument("--log_file", help="path to write log output", default=None)
    args = parser.parse_args()

    run(args.config, args.output_file, log_file=args.log_file)