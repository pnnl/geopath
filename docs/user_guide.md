# User Guide

This section provides detailed instructions and examples for using `geopath`.


## Configuration File

The transmission router can be run by either providing a `.toml` configuration file or a dictionary of input settings to `run_transmission.py`

```toml
[run_settings]
input_file = <path/to/coordinate_file.csv>
template_grid_path = <path/to/template_grid.tif>

[line_settings.<line_type1>]
base_cost_dollars_per_km = <base_cost>
afudc_overhead_cost_fraction = <afucd_overhead_cost_fraction>
acsr_multiplier = <acsr_multipler>
acss_multiplier = <acss_multipler>
htls_multiplier = <htls_multipler>
lattice_multiplier = <lattice_multipler>
tubular_steel_multiplier = <tubular_steel_multipler>
row_width_meters = <row_width_meters>

...


[layers.<layer_name1>]
file_path = <path/to/layer1.tif>
type = <layer_type>

[layers.<layer_name2>]
file_path = <path/to/layer2.tif>
type = <layer_type>
[layers.<layer_name2>.value_map]
<raster_value_1>  = <mapped_value_1>
<raster_value_2>  = <mapped_value_2>
...
```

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

## Formulation

#### Search Algorithm

The A* search algorithm is a popular pathfinding algorithm for finding a path from a source node to a goal node given a weighted matrix to traverse across [1]. A* is a combination of Dijkstra’s Algorithm which repeatedly examines all neighboring route options to the given node and the Greedy Best-First-Search algorithm which uses a heuristic based on the neighboring node’s distance from the goal. Dijkstra’s is guaranteed to find the shortest path but is computationally slow. Greedy Best-First-Search is fast but does not consider the total cost/length of the line [2].



A* solves by identifying neighboring grid cells (vertices) to a given point and determining which vertex (n) has the lowest f(n).

$$f(n) = g(n) + h(n)$$

where,

$n$ = grid cell under consideration

$g(n)$ = exact cost of building from start to point n 

$h(n)$ = heuristic estimated cost from n to goal 



[1] P. E. Hart, N. J. Nilsson and B. Raphael, "A Formal Basis for the Heuristic Determination of Minimum Cost Paths," in IEEE Transactions on Systems Science and Cybernetics, vol. 4, no. 2, pp. 100-107, July 1968, doi: 10.1109/TSSC.1968.300136

[2] Patel, Amit. 2024. Introduction to A*. Available online: https://theory.stanford.edu/~amitp/GameProgramming/AStarComparison.html
