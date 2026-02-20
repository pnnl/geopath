# geopath

A Python software package for least-cost transmission line routing.

## Description

`geopath` provides utilities for working with geospatial grid layers, coordinate transformations, and cost surface analysis for transmission routing and related spatial workflows. It includes:

- Tools for converting between latitude/longitude and projected coordinate systems
- Utilities for building cost and navigation grids from configuration dictionaries
- Support for exclusion, multiplier, direct, and mapped cost layers
- Ready-to-use routines for integrating with geospatial data and modeling pipelines

<p align="center">
  <a href="https://www.python.org/">
    <img alt="Python" src="https://img.shields.io/badge/python-%3E%3D3.11-6e4aff?logo=python&logoColor=white" />
  </a>
  <a href="https://geopandas.org/">
    <img alt="geopandas" src="https://img.shields.io/badge/geopandas-%3E%3D0.10.0-43a047?logo=geopandas&logoColor=white" />
  </a>
  <a href="https://pandas.pydata.org/">
    <img alt="pandas" src="https://img.shields.io/badge/pandas-%3E%3D1.0.0-150458?logo=pandas&logoColor=white" />
  </a>
  <a href="https://numpy.org/">
    <img alt="numpy" src="https://img.shields.io/badge/numpy-%3E%3D1.20.0-013243?logo=numpy&logoColor=white" />
  </a>
  <a href="https://tqdm.github.io/">
    <img alt="tqdm" src="https://img.shields.io/badge/tqdm-%3E%3D4.0.0-f9a825?logoColor=black" />
  </a>
  <a href="https://joblib.readthedocs.io/">
    <img alt="joblib" src="https://img.shields.io/badge/joblib-%3E%3D1.0.0-ff7043?logoColor=white" />
  </a>
  <a href="https://rasterio.readthedocs.io/">
    <img alt="rasterio" src="https://img.shields.io/badge/rasterio-%3E%3D1.2.0-00897b?logoColor=white" />
  </a>
  <a href="https://shapely.readthedocs.io/">
    <img alt="shapely" src="https://img.shields.io/badge/shapely-%3E%3D1.7.0-7e57c2?logoColor=white" />
  </a>
  <a href="https://github.com/hukkin/tomli">
    <img alt="tomli" src="https://img.shields.io/badge/tomli-%3E%3D1.0.0-546e7a?logoColor=white" />
  </a>
</p>

---

## Installation

```bash
pip install .
```

## Usage

Import functions from the package after installation:

```python
from run_transmission import run
```

## Disclaimer

```
This material was prepared as an account of work sponsored by an agency of the
United States Government.  Neither the United States Government nor the United
States Department of Energy, nor Battelle, nor any of their employees, nor any
jurisdiction or organization that has cooperated in the development of these
materials, makes any warranty, express or implied, or assumes any legal
liability or responsibility for the accuracy, completeness, or usefulness or
any information, apparatus, product, software, or process disclosed, or
represents that its use would not infringe privately owned rights.

Reference herein to any specific commercial product, process, or service by
trade name, trademark, manufacturer, or otherwise does not necessarily
constitute or imply its endorsement, recommendation, or favoring by the United
States Government or any agency thereof, or Battelle Memorial Institute. The
views and opinions of authors expressed herein do not necessarily state or
reflect those of the United States Government or any agency thereof.

                 PACIFIC NORTHWEST NATIONAL LABORATORY
                              operated by
                                BATTELLE
                                for the
                   UNITED STATES DEPARTMENT OF ENERGY
                    under Contract DE-AC05-76RL01830

---
```
