import heapq
import math
import numpy as np


def calc_euclidean(
        a: tuple, 
        b: tuple) -> float:
    """
    Calculate the Euclidean distance between points a and b.

    Args:
        a: point a
        b: point b
    
    Returns:
        Euclidean distance between points a and b
    """
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


def get_neighboring_grid_cells(
        current_n:tuple) -> list:
    """
    Get neighboring grid cells.

    Args:
        current_n: current grid cell (row, col)
    
    Returns:
        list of neighboring grid cells (row, col)
    """
    # Define the 8 neighboring grid cells
    left = (-1, 0)
    right = (1, 0)
    down = (0, -1)
    up = (0, 1)
    left_down = (-1, -1)
    left_up = (-1, 1)
    right_down = (1, -1)
    right_up = (1, 1)
    
    # Get the neighbors of the current node (up, down, left, right, and diagonals)
    neighbors = [(current_n[0]+dx, current_n[1]+dy) for dx, dy in 
                 [left, right, down, up, left_down, left_up, right_down, right_up]]

    return neighbors


def validate_neighbors(neighbors, grid):
    """
    Validate neighboring grid cells.

    Compares neighboring grid cells to the grid dimensions and returns a list of valid neighbors,
    removing any neighbors that are out of bounds or impassible (= -1).

    Args:
        neighbors: list of neighboring grid cells
        grid: 2D navigation grid
    
    Returns:
        list of valid neighboring grid cells
    """

    # Get the dimensions of the grid
    grid_rows, grid_cols = len(grid), len(grid[0])

    # Validate neighbors
    valid_neighbors = []
    for n in neighbors:

        # Check if the neighbor is within the grid bounds not impassible
        n_row = n[0]
        n_col = n[1]
        if 0 <= n_row < grid_rows and 0 <= n_col < grid_cols and grid[n_row][n_col] != -1:
            valid_neighbors.append(n)

        else:
            continue

    return valid_neighbors


def calculate_move_cost(current: tuple, 
                        neighbor: tuple, 
                        multiplier_grid: np.ndarray, 
                        transmission_cost_km: float,
                        distance_km:float,
                        weight:float=0.5) -> float:
    """
    Calculate the cost of moving from the current grid cell to a neighboring grid cell.

    The cost of moving from the current grid cell to a neighboring grid cell is calculated as the 
    Euclidean distance between the two grid cells multiplied by weighted cost of building transmission across
     the remaining portion of the current cell and halfway into the neighboring cell. The transmission cost
      is the cost to build the transmission ($/meter) multiplier by the cost multiplier of the appropriate grid cell. 
      The output of this function only returns the additional cost due to the multiplier, not inclusive of
      the base transmission line cost.

    Args:
        current: current grid cell
        neighbor: neighboring grid cell
        multiplier_grid: numpy n-dimensional array of cost multipliers
        transmission_cost_km: cost to build transmission ($/km)
        distance_km: Euclidean distance between the current and neighboring grid cells in km
        weight: weight of the cost multiplier for the current grid cell (default is 0.5). Must be 0 <= weight <= 1.
    
    Returns:
        Additional cost of moving from the current grid cell to the neighboring grid cell
    """

    # Get the cost multiplier at the current grid cell
    multiplier_c = multiplier_grid[current[0], current[1]]

    # Get the cost multiplier at the neighboring grid cell
    multiplier_n = multiplier_grid[neighbor[0], neighbor[1]]

    # Calculate the base transmission cost
    base_transmission_cost = distance_km * transmission_cost_km

    # Calculate the cost of moving across the remainder of the current grid cell to the edge of the neighbor grid cell
    move_cost_current = ( weight * base_transmission_cost * multiplier_c ) - ( weight * base_transmission_cost )

    # Calculate the cost of moving across the remainder of the current grid cell to the edge of the neighbor grid cell
    move_cost_neighbor = ( (1 - weight) * base_transmission_cost * multiplier_n ) - ( (1 - weight) * base_transmission_cost )

    return move_cost_current + move_cost_neighbor


def calculate_row_cost(current: tuple, 
                        neighbor: tuple, 
                        row_grid: np.ndarray, 
                        row_width_meters: float,
                        distance_km: float,
                        weight: float=0.5)-> float:
    """
    Calculate the cost of moving from the current grid cell to a neighboring grid cell.

    The row cost of moving from the current grid cell to a neighboring grid cell is calculated as the
    Euclidean distance between the two grid cells multiplied by weighted cost of row for
        the remaining portion of the current cell and halfway into the neighboring cell. 
        The output of this function only returns the total ROW cost for the given row_grid.

    Args:
        current: current grid cell
        neighbor: neighboring grid cell
        row_grid: numpy n-dimensional array of row costs
        row_width_meters: width of the ROW for line in meters
        distance_km: Euclidean distance between the current and neighboring grid cells in km
        weight: weight of the cost for the current grid cell (default is 0.5). Must be 0 <= weight <= 1.
    """
    
    # Get the row cost at the current grid cell
    row_cost_c = row_grid[current[0], current[1]]

    # Get the row cost at the neighboring grid cell
    row_cost_n = row_grid[neighbor[0], neighbor[1]]

    # Calculate ROW area
    row_width_km = row_width_meters / 1000
    row_area = row_width_km * distance_km

    # Calculate the cost of moving across the remainder of the current grid cell to the edge of the neighbor grid cell
    row_cost_current = ( weight * row_cost_c * row_area )

    # Calculate the cost of moving across the remainder of the current grid cell to the edge of the neighbor grid cell
    row_cost_neighbor =  ( (1 - weight) * row_cost_n * row_area )

    return row_cost_current + row_cost_neighbor


def calculate_direct_cost(neighbor:tuple,
                          direct_grid:np.ndarray) -> float:
    """
    
    Calculate the direct cost of moving from the current grid cell to a neighboring grid cell.
    
    This function collects the direct cost incurred if the path moves into the neighboring grid cell.
    The cost is a direct cost and not based on row width or weighted by the current grid cell. These 
    represent costs incurred if any portion of the neighboring grid cell is entered. No portion of the 
    current grid cell is included to avoid double counting.
    
    Args:
        neighbor: neighboring grid cell
        direct_grid: numpy n-dimensional array of direct costs

    Returns:
        Direct cost of moving from the current grid cell to the neighboring grid cell.
    """    

    return direct_grid[neighbor[0], neighbor[1]]

def calculate_override_multiplier(neighbor:tuple,
                                    override_grid:np.ndarray) -> float:
    """
    
    Calculate the overrid value of the neighboring grid cell.
    
    The override value is intended as an overarching multiplier to all other costs. For example, a grid cell with
    an override value of 0 won't be just + $0 but, rather, will make the ENTIRE cost of entering that grid cell $0 as it
    will eliminate any direct, row, or other costs. Note that this multiplier is not applied to the base transmission cost.
    This is intended to highlight areas where there are discounts or incentives to build transmission regardless of other
    characteristics such as transmission corridors or areas with established ROW
    
    Args:
        neighbor: neighboring grid cell
        override_grid: numpy n-dimensional array of override multipliers

    Returns:
        Direct cost of moving from the current grid cell to the neighboring grid cell.
    """    

    return override_grid[neighbor[0], neighbor[1]]


def calculate_g_n(current, n, multiplier_grid_list, row_grid_list, direct_grid_list, override_grid_list, transmission_cost_km, row_width_meters, g):
    """
    Calculate the cost to reach the neighbor cell from the start cell.

    The cost to reach the neighbor cell from the start cell is calculated as the cost to reach the current cell
    plus the cost to move from the current cell to the neighbor cell. The cost to move from the current cell to the
    neighbor cell is calculated as the base transmission cost multiplied by the Euclidean distance between the two
    cells plus the additional cost due to cost multipliers in the layer dictionary (e.g., terrain based multipliers), plus
    row-based costs based on the row width and the amount of row in the current cell and the amount of row in the
    neighbor cell, and any direct costs incurred by entering the neighboring cells.

    Args:
        current: current grid cell
        n: neighboring grid cell
        multiplier_grid_list: list of numpy n-dimensional arrays of cost multipliers
        row_grid_list: list of numpy n-dimensional arrays of row costs
        direct_grid_list: list of numpy n-dimensional arrays of direct costs
        override_grid_list: list of numpy n-dimensional arrays of override multipliers (grid cells that reduce cost to 0, for example)
        transmission_cost_km: baseline cost to build transmission ($/km)
        row_width_meters: width of the ROW for line in meters
        g: dictionary of the cost to reach each cell from the start cell as a dictionary of grid cell coordinates and cost.

    Returns:
        The cost to reach the neighbor cell from the start cell.
    """

    # calculate euclidean distance between current cell and neighbor cell in km
    distance_n = calc_euclidean(current, n)

    # starting move cost is the base transmission cost across entire distance
    move_cost = transmission_cost_km * distance_n

    # loop through any multiplier layers to capture the added on costs
    additional_move_cost = 0
    for multiplier_grid in multiplier_grid_list:
        
        # Calculate the additional cost to move from the current node to the neighbor based on the distance, transmission_cost, and cost multipliers
        move_cost_i =  calculate_move_cost(current, n, multiplier_grid, transmission_cost_km, distance_n)
        additional_move_cost += move_cost_i

    row_cost = 0
    # loop through any row layers 
    for row_grid in row_grid_list:
        
        # Calculate the row cost from the current node to the neighbor based on the distance, line row width and row cost
        row_cost_i =  calculate_row_cost(current, n, row_grid, row_width_meters, distance_n)
        row_cost += row_cost_i

    direct_cost = 0
    # loop through any direct cost layers 
    for direct_grid in direct_grid_list:
        
        # Calculate the row cost from the current node to the neighbor based on the distance, line row width and row cost
        direct_cost_i =  calculate_direct_cost(n, direct_grid)
        direct_cost += direct_cost_i

    # loop through override cost layers
    override_multiplier_list = []
    for override_grid in override_grid_list:
        # Calculate the override multiplier for the neighbor
        override_multiplier = calculate_override_multiplier(n, override_grid)
        override_multiplier_list.append(override_multiplier)

    # calculate the average override multiplier
    if len(override_multiplier_list) == 0:
        avg_multiplier = 1
    else:
        avg_multiplier = np.mean(override_multiplier_list)
    
    # calculate g(n) as cost up to current cell + direct cost incurred when moving into neighbor cell + line cost to move into cell + row cost
    g_n = g[current] + move_cost + additional_move_cost  + direct_cost + (row_cost * avg_multiplier)

    return g_n


def validate_coord(coord: tuple,
                   coord_type: str,
                    navigation_grid: np.ndarray) -> bool:
    """
    Validate the grid cell coordinates.Check if the grid cell coordinates are within the bounds of the navigation grid.
    
    Args:
        coord: grid cell coordinates
        coord_type: type of coordinates (start or goal)
        navigation_grid: 2D grid navigation grid
        
    Returns:
        True if the grid cell coordinates are within the bounds of the navigation grid, False otherwise.
    """
    
    # Get the dimensions of the grid
    grid_rows, grid_cols = len(navigation_grid), len(navigation_grid[0])

    # get the row and column of the coordinates
    row, col = coord[0], coord[1]

    # raise an error if the coordinates are out of bounds
    if 0 <= row < grid_rows and 0 <= col < grid_cols:
        return None 
    else:
        raise ValueError(f"{coord_type} coordinates are out of bounds.")


def determine_path(start: tuple, 
                   goal: tuple, 
                   navigation_grid: np.ndarray, 
                   transmission_cost_km: float, 
                   row_width_meters: float,
                   multiplier_grid_list: list, 
                   row_grid_list: list, 
                   direct_grid_list:list,
                   override_grid_list: list
                   ) -> tuple:
    """
    Determine the path and cost of path from the start to the goal using the A* algorithm.

    The A* algorithm is used to determine the path from the start to the goal grid cell while considering the cost of
    building transmission lines, the cost of ROW, and any direct costs. The algorithm uses a priority queue to explore 
    the grid cells

    Args:
        start: starting grid cell
        goal: goal grid cell
        navigation_grid: 2D grid of navigation costs
        transmission_cost_km: cost to build transmission ($/km)
        row_width_meters: width of the ROW for line in meters
        multiplier_grid_list: list of numpy n-dimensional arrays of cost multipliers
        row_grid_list: list of numpy n-dimensional arrays of row costs
        direct_grid_list: list of numpy n-dimensional arrays of direct costs

    Returns:
        Path from the start to the goal as a list of grid cells and a dictionary of the cost to reach each cell from
        the start cell as a dictionary of grid cell coordinates and cost.
    """

    # create a heap queue to store the open set of nodes to explore and their associated f(n) values
    open_set = []
    heapq.heappush(open_set, (0, start))

    # Dictionary to store the path
    came_from = {}

    # Dictionary to store the actual cost g(n) from start to the current node (not including heuristic)
    g = {start: 0}

    # Dictionary to store the estimated total cost from start to goal (including heuristic)
    f = {start: g[start] + calc_euclidean(start, goal)}

    # while there are nodes to explore
    while open_set:
        
        # retrieve the node with the lowest f(n)
        _, current = heapq.heappop(open_set)

        # If the popped node is the goal node, reconstruct and return the path
        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
                
            path.append(start) # add the starting point
            path.reverse() # reverse the path order
            
            return path, g

        # get list of neighboring cells
        neighbors = get_neighboring_grid_cells(current) 

        # remove neighbors that are out of bounds or excluded
        valid_neighbors = validate_neighbors(neighbors, navigation_grid)

        for n in valid_neighbors:
            
            # calculate g(n) for the neighbor
            g_n = calculate_g_n(current, n, multiplier_grid_list, row_grid_list, direct_grid_list, override_grid_list, 
                                transmission_cost_km, row_width_meters, g)

            # If the neighbor is not in g or g_n is lower than the current cost to reach neighbor
            if (n not in g) or (g_n < g[n]):
                
                # add coordinates of the grid cell we're moving from (current) to the came from dict tied to neighbor coord
                came_from[n] = current 
                
                # add the neighboring cell coords to the dict and set its cost = g_n
                g[n] = g_n 

                # calculate heuristic as building transmission from n to goal in straight line
                h_n = calc_euclidean(n, goal) * transmission_cost_km
                
                # add heuristic to g(n) to get f(n)
                f[n] = g_n + h_n

                # add the total cost and the coordinates of n to the open_set
                heapq.heappush(open_set, (f[n], n))

    # Return None if there is no path to the goal
    return [], np.nan
