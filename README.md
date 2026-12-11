# geopath

A Python software package for least-cost transmission line routing.

## Description

`geopath` is a Python package for least-cost transmission line routing. Given a set of start/goal connection points and a set of geospatial cost raster layers (e.g. terrain slope, land cover, right-of-way acquisition cost, environmental sensitivity, existing infrastructure, and exclusion zones), geopath identifies the lowest-cost physical route for a new transmission line between each pair of points, accounting for the real-world geographic, regulatory, and engineering factors that drive where transmission infrastructure can and should be built.

<p align="center">
  <img alt="Example CONUS transmission routing cost surface, 230kV, in $ million per km" src="docs/_static/conus_cost_surface.png" width="800" />
</p>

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
  <a href="https://pnnl.github.io/geopath/">
    <img alt="Documentation" src="https://img.shields.io/badge/docs-pnnl.github.io%2Fgeopath-2c5f8a" />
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

## Documentation

Full documentation -- including an About page describing the model, a
runnable Quickstart, and a complete User Guide -- is hosted at
**[pnnl.github.io/geopath](https://pnnl.github.io/geopath/)**. This site is
rebuilt and redeployed automatically whenever changes are merged into
`main`.

The documentation source lives in the `docs/` directory of this repository
and can also be built locally with Sphinx (see
[Contributing](docs/contributing.md)) if you'd rather browse it offline or
are working on a docs change yourself.

## Citation

If you use `geopath` in your work, please cite it using the metadata in
[`CITATION.cff`](CITATION.cff), or via the "Cite this repository" button on
the [GitHub repository page](https://github.com/pnnl/geopath).

## License

`geopath` is released under the [BSD 2-Clause License](LICENSE).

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
