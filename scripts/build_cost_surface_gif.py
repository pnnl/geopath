"""
Build the CONUS transmission routing cost-surface figure (identical recipe to
the one used for docs/_static/conus_cost_surface.png / README.md) and animate
two routed transmission lines being drawn across it as an alpha-channel GIF.

This is a standalone, one-off visualization script -- it is NOT part of the
installable `geopath` package and is not imported by anything else. Outputs
(the .gif, and the large CONUS raster/shapefile inputs it reads) are not
committed to the repository; see .gitignore.

--------------------------------------------------------------------------
Two-stage design
--------------------------------------------------------------------------
Stage 1 (run_router, expensive, run ONCE): calls the real geopath A* router
(geopath.run_transmission.run) for two long-haul routes and caches the
resulting routed line geometries to scripts/_cache/routed_lines.geojson.
Each route takes roughly 1-2 minutes to solve over the full CONUS grid, so
this stage is skipped automatically if the cache file already exists.

Stage 2 (build_gif, fast, run every time): rebuilds the flat CONUS cost
surface (same arithmetic as the static PNG), loads the cached routed line
geometries from Stage 1, and renders an animated GIF where both lines are
progressively drawn across the cost surface at the same time.

--------------------------------------------------------------------------
Usage
--------------------------------------------------------------------------
    python build_cost_surface_gif.py

Requires local, non-package data paths that are NOT part of this repository
(full CONUS-extent cost rasters + a US states shapefile) -- see the PATHS
section below. This script is only runnable on a machine that has that
source data available; it is kept here mainly as a reproducible record of
how docs/_static/conus_cost_surface.png and a possible future
docs/_static/conus_routing.gif were produced.
"""

import os
import sys

import geopandas as gpd
import imageio.v2 as imageio
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from rasterio.plot import show
from shapely.geometry import LineString

# --------------------------------------------------------------------------
# Paths (local machine only -- not part of the repo, see module docstring)
# --------------------------------------------------------------------------
GEOPATH_SRC = "/Users/mong275/local_projects/futuregrid/final_processing/geopath/src"
CONFIG_DIR = "/Users/mong275/local_projects/futuregrid/final_processing"
CONFIG_FILE = os.path.join(CONFIG_DIR, "ntpv2_config.toml")
US_STATES_SHP = "/Users/mong275/local_projects/archive/reference_geospatial_files/tl_2022_us_state/tl_2022_us_state.shp"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(SCRIPT_DIR, "_cache")
ROUTES_CACHE = os.path.join(CACHE_DIR, "routed_lines.geojson")
# Raw (unoptimized) GIF goes to the cache dir; the final optimized GIF that
# actually gets used by docs/README is written to docs/_static/ directly
# (see optimize_gif() at the bottom of build_gif()).
RAW_OUTPUT_GIF = os.path.join(CACHE_DIR, "conus_routing_raw.gif")
FINAL_OUTPUT_GIF = os.path.join(SCRIPT_DIR, "..", "docs", "_static", "conus_routing.gif")

if GEOPATH_SRC not in sys.path:
    sys.path.insert(0, GEOPATH_SRC)

LINE_TYPE = "single_circuit_500kv"
EXCLUDED_STUSPS = {"AK", "HI", "AS", "GU", "MP", "PR", "VI"}
VMIN = 2_000_000  # $/km, floors the color scale so colors match the static conus_cost_surface.png more closely
VMAX = 4_500_000  # $/km, matches the static conus_cost_surface.png color scale

# Two long-haul routes to animate simultaneously: West Coast -> Colorado,
# and Nebraska -> Georgia. Each takes ~1-2 minutes to solve with the real
# A* router, so routing only happens once and is cached (see run_router()).
ROUTE_CONNECTIONS = pd.DataFrame(
    [
        {
            "start_id": "los_angeles",
            "start_lat": 34.0522,
            "start_lon": -118.2437,
            "goal_id": "denver",
            "goal_lat": 39.7392,
            "goal_lon": -104.9903,
            "line_type": LINE_TYPE,
            "conductor": "acss",
            "structure": "tubular_steel",
        },
        {
            "start_id": "omaha",
            "start_lat": 41.2565,
            "start_lon": -95.9345,
            "goal_id": "atlanta",
            "goal_lat": 33.7490,
            "goal_lon": -84.3880,
            "line_type": LINE_TYPE,
            "conductor": "acss",
            "structure": "tubular_steel",
        },
    ]
)


def run_router() -> gpd.GeoDataFrame:
    """
    Run the real geopath A* router for both long-haul routes and cache the
    result to ROUTES_CACHE. Skips routing entirely if the cache already
    exists -- the model only ever needs to be run once.
    """
    if os.path.exists(ROUTES_CACHE):
        print(f"Using cached routed lines: {ROUTES_CACHE}")
        return gpd.read_file(ROUTES_CACHE)

    print("No cached routes found -- running geopath A* router "
          "(this takes a couple of minutes per route)...")
    from geopath import run_transmission as rt

    gdf = rt.run(config_file=CONFIG_FILE, connection_df=ROUTE_CONNECTIONS, verbose=True)

    os.makedirs(CACHE_DIR, exist_ok=True)
    gdf.to_file(ROUTES_CACHE, driver="GeoJSON")
    print(f"Cached routed lines to {ROUTES_CACHE}")
    return gdf


def build_cost_surface():
    """
    Rebuild the flat CONUS transmission cost surface, using the exact same
    arithmetic as docs/_static/conus_cost_surface.png / README.md's figure:
    line costs (mapped-multiplier layers) + ROW costs + AFUDC overhead,
    masked by exclusion zones.

    Returns:
        final_cost_array, transform, us_shp (CONUS-filtered states
        GeoDataFrame in ESRI:102003), (xMin, xMax, yMin, yMax) plot bounds.
    """
    from geopath import read_config, build_grid_layers

    config = read_config.get_config(CONFIG_FILE)

    layers = config["layers"]
    for name, info in layers.items():
        p = info["file_path"]
        if not os.path.isabs(p):
            info["file_path"] = os.path.join(CONFIG_DIR, p)

    template_path = config["run_settings"]["template_grid_path"]
    if not os.path.isabs(template_path):
        template_path = os.path.join(CONFIG_DIR, template_path)

    line_settings = config["line_settings"][LINE_TYPE]
    initial_cost_dollars_per_km = line_settings["base_cost_dollars_per_km"]
    afudc_overhead_cost_fraction = line_settings["afudc_overhead_cost_fraction"]
    row_width_meters = line_settings["row_width_meters"]

    multiplier_grid_list, row_grid_list, direct_grid_list, override_grid_list = (
        build_grid_layers.build_cost_grid_lists(layers)
    )

    with rasterio.open(template_path) as src:
        transform = src.transform

    # line (multiplier-driven) costs
    line_cost_array = None
    for mapped_layer_array in multiplier_grid_list:
        cost_adder_array = (
            initial_cost_dollars_per_km * mapped_layer_array
        ) - initial_cost_dollars_per_km
        line_cost_array = (
            cost_adder_array if line_cost_array is None else line_cost_array + cost_adder_array
        )
    line_cost_array = line_cost_array + initial_cost_dollars_per_km

    # ROW costs
    meters_per_km = 1000
    m2_per_km2 = 1_000_000
    row_area_km_sq = (row_width_meters * meters_per_km) / m2_per_km2

    row_cost_array = None
    for row_layer_array in row_grid_list:
        row_cost_array = (
            row_layer_array.astype(float).copy()
            if row_cost_array is None
            else row_cost_array + row_layer_array
        )
    row_cost_array = row_cost_array * row_area_km_sq

    # exclusions
    navigation_grid, _, _, _ = build_grid_layers.build_navigation_grid(
        layer_dict=layers, template_path=template_path
    )
    exclusion_array = np.where(navigation_grid == -1, -1, 1)

    # final cost layer
    final_cost_array = (line_cost_array + row_cost_array) + (
        (line_cost_array + row_cost_array) * afudc_overhead_cost_fraction
    )
    final_cost_array = final_cost_array * exclusion_array
    final_cost_array = np.where(final_cost_array < 0, -1, final_cost_array)
    final_cost_array = final_cost_array.astype(int)

    # CONUS boundary + plot bounds
    us_shp = gpd.read_file(US_STATES_SHP)
    us_shp = us_shp[~us_shp["STUSPS"].isin(EXCLUDED_STUSPS)].copy()
    us_shp = us_shp.to_crs("ESRI:102003")
    bounds = us_shp.dissolve().geometry.bounds
    xMin, yMin = bounds["minx"].iloc[0], bounds["miny"].iloc[0]
    xMax, yMax = bounds["maxx"].iloc[0], bounds["maxy"].iloc[0]

    return final_cost_array, exclusion_array, transform, us_shp, (xMin, xMax, yMin, yMax)


def build_gif(n_frames: int = 60, fps: int = 20):
    """
    Render the animated GIF: the CONUS cost surface as a static basemap,
    with both routed lines progressively drawn across it over n_frames,
    advancing together.
    """
    final_cost_array, exclusion_array, transform, us_shp, (xMin, xMax, yMin, yMax) = (
        build_cost_surface()
    )
    routes_gdf = run_router().to_crs("ESRI:102003")

    exclusion_array_plot = np.where(exclusion_array == -1, 1, np.nan)

    # precompute per-route vertex arrays and the per-frame reveal index
    route_coords = {}
    for _, row in routes_gdf.iterrows():
        route_coords[row["start_id"]] = np.array(row.geometry.coords)

    frames = []
    os.makedirs(CACHE_DIR, exist_ok=True)

    for frame_i in range(1, n_frames + 1):
        frac = frame_i / n_frames

        fig, ax = plt.subplots(figsize=(15, 11))
        ax.set_axis_off()

        show(final_cost_array, ax=ax, cmap="inferno", transform=transform, vmin=VMIN, vmax=VMAX)
        show(exclusion_array_plot, ax=ax, cmap="Greys", transform=transform)
        us_shp.boundary.plot(ax=ax, color="black", zorder=3, linewidth=0.5)

        for start_id, coords in route_coords.items():
            n_reveal = max(2, int(len(coords) * frac))
            partial = coords[:n_reveal]
            ax.plot(
                partial[:, 0], partial[:, 1],
                color="black", linestyle=(0, (4, 3)),
                linewidth=1.2, zorder=4, solid_capstyle="round",
            )
            # leading "pulse" marker at the tip of the growing line
            if n_reveal < len(coords):
                ax.scatter(
                    *partial[-1], color="black",
                    s=20, zorder=5, edgecolor="white", linewidth=0.5,
                )

        ax.set_xlim(xMin, xMax)
        ax.set_ylim(yMin, yMax)

        legend_ax = ax.inset_axes([0.03, 0.06, 0.22, 0.025])
        norm = mpl.colors.Normalize(vmin=VMIN / 1_000_000, vmax=VMAX / 1_000_000)
        fig.colorbar(
            mpl.cm.ScalarMappable(norm=norm, cmap="inferno"),
            cax=legend_ax, orientation="horizontal",
        )
        legend_ax.set_title("$Million/km", fontsize=9, pad=2)
        legend_ax.tick_params(labelsize=7)

        fig.canvas.draw()
        frame_path = os.path.join(CACHE_DIR, f"_frame_{frame_i:03d}.png")
        fig.savefig(frame_path, dpi=100, bbox_inches="tight")
        plt.close(fig)
        frames.append(imageio.imread(frame_path))
        os.remove(frame_path)
        print(f"rendered frame {frame_i}/{n_frames}")

    # hold the last (fully-drawn) frame for a couple extra beats before looping
    frames.extend([frames[-1]] * int(fps * 1.5))

    imageio.mimsave(RAW_OUTPUT_GIF, frames, fps=fps)
    print(f"wrote {RAW_OUTPUT_GIF}")

    optimize_gif(RAW_OUTPUT_GIF, FINAL_OUTPUT_GIF)


def optimize_gif(src_path: str, dst_path: str):
    """
    Shrink the raw rendered GIF with gifsicle (lossy compression + capped
    color palette). Matplotlib-rendered GIFs are enormous (tens of MB)
    because every frame redraws the full-color cost-surface raster;
    gifsicle brings this down to a few hundred KB, suitable for committing
    to the repo as a docs/README asset.

    Requires gifsicle to be installed (e.g. `brew install gifsicle`).
    """
    import shutil
    import subprocess

    if shutil.which("gifsicle") is None:
        print(
            "gifsicle not found on PATH -- skipping optimization. "
            f"Install it (e.g. `brew install gifsicle`) and re-run, or "
            f"manually copy {src_path} to {dst_path}."
        )
        return

    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    subprocess.run(
        [
            "gifsicle", "-O3", "--lossy=30", "--colors", "256",
            src_path, "-o", dst_path,
        ],
        check=True,
    )
    print(
        f"optimized GIF written to {dst_path} "
        f"({os.path.getsize(dst_path) / 1024:.0f} KB, was "
        f"{os.path.getsize(src_path) / 1024:.0f} KB)"
    )


if __name__ == "__main__":
    build_gif()
