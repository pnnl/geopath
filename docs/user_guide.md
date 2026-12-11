# User Guide

This section provides detailed instructions and examples for using `geopath`.


## Configuration File

The transmission router can be run by either providing a `.toml` configuration file or a dictionary of input settings to `run_transmission`. Below is a complete, real example (trimmed from the sample configuration bundled with the [Quickstart notebook](quickstart.ipynb) at `example_data/config.toml`), showing one line type for each of the three `[run_settings]`/`[line_settings]`/`[layers]` sections and one layer of each type geopath supports:

```toml
[run_settings]
input_file = "connections.csv"
template_grid_path = "template_areas.tif" # can be set to one of the available grid rasters

[line_settings.single_circuit_230kv]
base_cost_dollars_per_km = 1040660
afudc_overhead_cost_fraction = 0.175
acsr_multiplier = 1.0
acss_multiplier = 1.0
htls_multiplier = 1.0
lattice_multiplier = 0.90
tubular_steel_multiplier = 1.0
row_width_meters = 38

# Additional [line_settings.<line_type>] tables can be added for each line
# type referenced in the input CSV (e.g. single_circuit_69kv, single_circuit_500kv).

[layers.row_cost]
file_path = "row_cost.tif"
type = "row"

[layers.slope]
file_path = "slope.tif"
type = "mapped_multiplier"
[layers.slope.value_map]
0 = 1
1 = 1
2 = 1.4
3 = 1.4
9 = 1.75

[layers.exclusion_areas]
file_path = "exclusion_areas.tif"
type = "exclusion"

[layers.existing_transmission]
file_path = "existing_transmission.tif"
type = "override_mapped_multiplier"
[layers.existing_transmission.value_map]
0 = 0 # 0 is a free ROW where raster values are 0
1 = 1
```

See the full 6-layer, 3-line-type version of this file at
`example_data/config.toml` at the repository root, used by the
[Quickstart notebook](quickstart.ipynb).


### Configuration Components

#### Run Settings
|variable| description | dtype|
|---|---|---|
|input_file|path to input file of coordinates to route between|str|
|template_grid_path|path to raster defining the navigation grid space|str|

#### Line Settings
|variable| description | dtype|
|---|---|---|
|line_settings|dictionary of line types|n/a|
|line_type| dictionary of line type attributes. Line types specified in input file must match line_type dictionary name |n/a|
|base_cost_dollars_per_km| $/km cost of line type corresponding to voltage level and AC vs. DC without additional cost adders |float|
|afudc_overhead_cost_fraction|Fraction of cost allocated to AFUDC (Allowance for Funds Used During Construction) overhead. Represents the estimated cost to finance the construction of the project. |float|
|acsr_multiplier| Cost multiplier applied if line uses ACSR (Aluminum Conductor Steel Reinforced) conductor|float|
|acss_multiplier| Cost multiplier applied if line uses ACSS (Aluminum Conductor Steel Supported) conductor|float|
|htls_multiplier | Cost multiplier applied if line uses HTLS (High-Temperature Low-Sag) conductor|float|
|lattice_multiplier| Cost multiplier applied if line uses lattice towers|float|
|tubular_steel_multiplier| Cost multiplier applied if line uses tubular steel |float|
|row_width_meters| Amount of width (in meters) around transmission line that right-of-way must be acquired |float|

#### Layers
|variable| description | dtype|
|---|---|---|
|layers|dictionary of layer types|n/a|
|layer_name|dictionary of layer parameters|n/a|
|file_path|path to raster file of cost layer|str|
|type| One of "multiplier", "mapped_multiplier", "row", "mapped_row", "direct", "mapped_direct", or "exclusion" | str |
|value_map [<i>conditional</i>] | If type specified is one of "mapped_multiplier", "mapped_row", or "mapped_direct" then a dictionary of value mappings must be provided. Format of dictionary is `{raster_value = mapped_cost_value}`. Values beyond highest raster value provided in config take on highest mapped value provided.| dict |

#### More information on layer types:

* **Multiplier** - Indicates that the baseline transmission cost that passes through each grid cell in this file takes on the cost multiplier of that grid cell. Values in this file type should be in the form of a multiplier of base transmission costs (e.g., 0.5, 1.5)
* **Mapped Multiplier** - The raster provided has raster values that represent a grid cell attribute (e.g., slope value). If this layer type is chosen, `value_map` must be provided. The value map indicates the grid cell value to cost multiplier mapping. For example, if {0:1.2} is provided, then all grid cells with a value of 0 will take on a cost multiplier value of 1.2. One mapping per grid cell value should be provided. The highest grid cell value mapped will apply to any grid cell with a value beyond that value.
* **ROW** - The raster provided with this type has costs that are dependent on the right-of-way spatial area around the transmission line, as determined by the line length passing through the grid cell * the `row_width_meters` value provided for the line type in the config file. Costs in this file type should provided in $/km<sup>2</sup>.
* **Mapped ROW** - Rasters with this file type follow the same format as mapped multiplier but the mapped values correspond to the ROW type values.
* **Direct** - If the raster file provided has this type, the values are interpreted as direct costs incurred if a transmission line passes through the corresponding grid cell. This represents additional fixed costs incurred that are not a function of line length or right-of-way area.
* **Mapped Direct** - Rasters with this file type follow the same format as mapped multiplier but the mapped values correspond to the direct type values.
* **Exclusion** - Indicates that any grid cell where the value of this layer is = 1 is excluded from routing options.


## Input Data

### Connection Coordinates and Line Parameter CSV
This file (`input_file` specified in the config.toml) is a csv of lat/longs (EPSG:4326) for source and target connection points and transmission line parameters for the transmission line to be routed between the source and target connection points. Transmission line characteristics must align with the options set in the configuration file.

Coordinates are provided in lat/lon (EPSG:4326) for ease of use, since this is the most common format for specifying geographic locations. Internally, `geopath` reprojects these coordinates to the equal-area CRS used by the cost raster layers (`ESRI:102003`, Albers Equal Area Conic -- see [Cost Raster Layers](#cost-raster-layers) below) before routing, since the navigation grid and all cost calculations operate in that projected space.

The table below describes the required columns that must be provided in the input file

|variable| description | dtype| example |
|---|---|---|---|
|start_id| starting position ID |str| `bus_1`|
|start_lat|starting position latitude (EPSG:4326) |float| `45.36` |
|start_lon|starting position longitude (EPSG:4326)|float| `-121.69` |
|goal_id| goal position ID |str| `bus_2`|
|goal_lat|goal position latitude (EPSG:4326) |float|` 46.85` |
|goal_lon|goal position longitude (EPSG:4326)|float| `-121.75` |
|line_type| one of the line type names specified in config file |str| `single_circuit_230kv` |
|conductor|one of `acss`,`acsr`, or `htls` |str|  `acss` |
|structure|one of `lattice` or `tubular_steel` |str| `lattice` |

**NOTE:** Additional data columns can be provided in the input csv file (e.g., additional identifying factors). These will be carried through to the output file.

### Cost Raster Layers

Geospatial data files must be in the `Albers Equal Area Conic (ESRI:102003)` coordinate reference system. Any raster layer provided must have the following spatial attributes:

|variable| description |
|---|---|
|Coordinate system | PROJCS[“USA_Contiguous_Albers_Equal_Area_Conic”, GEOGCS[“GCS_North_American_1983”, DATUM[“North_American_Datum_1983”,SPHEROID[“GRS_1980”,6378137.0,298.257222101]], PRIMEM[“Greenwich”,0.0], UNIT[“Degree”,0.0174532925199433]], PROJECTION[“Albers_Conic_Equal_Area”], PARAMETER[“false_easting”,0.0], PARAMETER[“false_northing”,0.0], PARAMETER[“longitude_of_center”,-96.0], PARAMETER[“standard_parallel_1”,29.5], PARAMETER[“standard_parallel_2”,45.5], PARAMETER[“latitude_of_center”,37.5],UNIT[“Meters”,1.0]] |
|Pixel Size|(1000, -1000)|
|Type|Byte|

**Note:** Spatial extent of input raster files do not have to conform to a required value. However, all input raster files provided **must** have the same extent and shape. For example, input files can represent spatial extent for a subregion (e.g.  Washington state) but all raster files provided must cover the same subregion extent.

## Default Values

If no line type parameters are included in the `input_file`, the default line type has an `acsr` conductor and is made of `tubular_steel`.

The following line settings are used as config defaults if no values are specified:

```python
{'base_cost_dollars_per_km': 636492},
{'afudc_overhead_cost_fraction' = 0.175},
{'acsr_multiplier' = 1.0},
{'tubular_steel_multiplier' = 1.0},
{'row_width_meters' = 38}
```

If no raster file paths are specified, a navigation grid will be created with the source and goal coordinates as the extent. The line returned will be the straight euclidean distance between points and the cost of the default transmission line across that distance.

## Edge Cases and Error Handling

This section describes what `geopath` does in a few situations that come
up in practice: a start and goal point that can't be connected, a
connection where the start and goal are the same point, and coordinates
that fall outside the raster/grid extent.

### Unroutable connections (e.g. a point isolated by exclusion zones)

If no path exists between a start and goal point -- for example, the goal
is on an "island" fully surrounded by `exclusion` cells, or an exclusion
zone forms a barrier with no way around it within the navigation grid's
extent -- the A* search exhausts all reachable cells without ever reaching
the goal. In this case:

- `thous_usd` is set to `NaN` for that connection.
- `geometry` is set to `None`/`NaN` for that connection (no line is drawn).
- An error is logged (visible in the console, or written to `log_file` if
  one was provided) in the form:
  `No path found for route <run_id> from <start_id> (<start_lat>, <start_lon>) to <goal_id> (<goal_lat>, <goal_lon>).`
- If `verbose=True`, a `✗ Failed route ...` message is also printed.
- **Routing continues for all other connections in the batch** -- an
  unroutable connection does not stop or fail the overall `run()` call.
  The returned GeoDataFrame still includes a row for the unroutable
  connection, with `NaN`/`None` values as described above, so you can
  filter on `thous_usd.isna()` afterward to identify which connections
  failed to route.

### Start equals goal

If a connection's start and goal coordinates resolve to the *same* grid
cell (e.g. identical lat/lon, or two different lat/lon pairs that happen to
fall within the same grid cell at the raster's resolution), `geopath`
treats this as a zero-length connection rather than attempting to search
for a path:

- `thous_usd` is set to `0`.
- `geometry` is set to `None`/`NaN` (there is no line to draw for a
  zero-length connection).
- If `verbose=True`, a `✓ Completed route ... (same coordinates)` message
  is printed -- this is treated as a successful (trivial) route, not a
  failure.

### Coordinates outside the grid extent

If a start or goal coordinate falls outside the bounds of the navigation
grid (for example, a connection point outside the spatial extent covered
by the cost raster layers, or a typo in the input CSV that puts a
coordinate in the wrong hemisphere), `geopath` raises a `ValueError`
(`"<start/goal> coordinates are out of bounds."`) rather than silently
skipping that connection.

Unlike an unroutable connection (see above), **this is not caught and
recovered from per-connection** -- it propagates up and interrupts the
`run()` call for the entire batch, not just the one offending connection.
If one connection in a larger input CSV has an out-of-bounds coordinate,
none of the connections in that run will produce output; the affected
connection should be identified and corrected (or removed) before
re-running. Note that `run()` first attempts parallel execution via
`joblib`; if a `ValueError` is raised there, it falls back to sequential
execution and the same `ValueError` is raised again from the sequential
path, so you will typically see a `Parallel execution failed: ...` message
followed by the `ValueError` traceback.

## Formulation

### Search Algorithm

The A* search algorithm is a popular pathfinding algorithm for finding a path from a source node to a goal node given a weighted matrix to traverse across [^hart1968]. A* is a combination of Dijkstra's Algorithm, which repeatedly examines all neighboring route options to the given node, and the Greedy Best-First-Search algorithm, which uses a heuristic based on the neighboring node's distance from the goal. Dijkstra's is guaranteed to find the shortest path but is computationally slow. Greedy Best-First-Search is fast but does not consider the total cost/length of the line [^patel2024].

A* solves by identifying neighboring grid cells (vertices) to a given point and determining which vertex $n$ has the lowest $f(n)$:

$$
f(n) = g(n) + h(n)
$$

where

- $n$ is the grid cell under consideration,
- $g(n)$ is the exact cost of building from the start to point $n$, and
- $h(n)$ is the heuristic estimated cost from $n$ to the goal.

The animation below illustrates A* exploring a small grid (start=top left corner, goal=bottom right corner), expanding outward from the start node and converging on the lowest-cost path to the goal while routing around obstacles:

```{figure} _static/astar_looping.gif
:alt: Animation of the A* search algorithm exploring a grid and finding a path around obstacles
:width: 320px
:align: center

A* search exploring a grid to find the lowest-cost path to the goal.
```

[^hart1968]: P. E. Hart, N. J. Nilsson and B. Raphael, "A Formal Basis for the Heuristic Determination of Minimum Cost Paths," in *IEEE Transactions on Systems Science and Cybernetics*, vol. 4, no. 2, pp. 100-107, July 1968, doi: 10.1109/TSSC.1968.300136

[^patel2024]: Patel, Amit. 2024. *Introduction to A\*.* Available online: <https://theory.stanford.edu/~amitp/GameProgramming/AStarComparison.html>
