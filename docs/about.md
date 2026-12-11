# geopath

## About

`geopath` is a Python package developed at Pacific Northwest National
Laboratory (PNNL) for **least-cost transmission line routing**. Given a set
of start/goal connection points and a set of geospatial cost raster layers
(e.g. terrain slope, land cover, right-of-way acquisition cost,
environmental sensitivity, existing infrastructure, and exclusion zones),
`geopath` identifies the lowest-cost physical route for a new transmission
line between each pair of points, accounting for the real-world
geographic, regulatory, and engineering factors that drive where
transmission infrastructure can be built.

```{figure} _static/conus_cost_surface.png
:alt: Map of the contiguous United States showing a transmission routing cost surface, from $0 to $4+ million per km, with higher costs in mountainous and environmentally sensitive regions.
:align: center

An example CONUS-wide transmission routing cost surface for a 230kV line,
in $ million/km, built from the same kinds of cost raster layers geopath
uses to route individual lines.
```

## How it works

At a high level, `geopath`:

1. Reads one or more geospatial raster layers describing the cost (or
   exclusion) of building transmission infrastructure through each 1-km resolution grid
   cell of a region, as defined in a [configuration file](user_guide.md#configuration-file).
2. Uses the [A* search algorithm](user_guide.md#search-algorithm) to
   iteratively explore the grid outward from the start point: at each step,
   it evaluates the candidate neighboring grid cells, computes the added
   cost of moving into each one from the relevant cost layers (terrain,
   right-of-way, exclusions, etc.) and line-type parameters (base cost per
   km, conductor and structure multipliers, right-of-way width), and
   chooses the lowest-cost direction to continue toward the goal --
   routing around exclusion zones and unfavorable terrain rather than
   traveling in a straight line.
3. Repeats this step-by-step expansion until the goal point is reached,
   then reconstructs the resulting lowest-cost path.
4. Returns the routed line geometries, lengths, and total costs as a
   GeoDataFrame, which can be written out as a shapefile or used directly
   in downstream analysis.

`geopath` is designed to support capacity expansion planning, scenario
analysis, and infrastructure siting studies where the physical routing cost
of new transmission -- not just its straight-line distance -- is an
important input.

## Where to go next

- [Getting Started](getting_started.md) -- install the package and see a
  minimal import example.
- [Quickstart](quickstart.ipynb) -- a worked example that routes several
  sample transmission lines and plots the results.
- [User Guide](user_guide.md) -- full configuration reference, input data
  requirements, and the A* routing formulation.
- [API Reference](api.md) -- function-level documentation.

```{toctree}
:maxdepth: 2
:hidden:

self
getting_started.md
quickstart.ipynb
user_guide.md
api.md
contributing.md
citation.md
disclaimer.md
license.md
```

