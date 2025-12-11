# Contributing

Thank you for your interest in contributing to **geopath**!

Whether you find a typo in the documentation, find a bug, or want to develop functionality that you think will make **geopath** more robust, you are welcome to contribute!

## Opening issues

If you find a bug or would like to contribute a new feature, please [open an issue](https://github.com/pnnl/geopath/issues) and select the template that fits your need.

## Contribution workflow

The following is the recommended workflow for contributing to **geopath**:

1. **Fork the repository** and then clone it locally:

   ```bash
   git clone https://github.com/<your-user-name>/geopath
   ```

   Cloning the repository will give you access to the test suite. It is important to install the package in development mode before running tests. This will give you the flexibility to make changes in the code without having to rebuild your package before running tests. To do this, run the following from your terminal in the `geopath` directory containing your `pyproject.toml` file:

   ```bash
   pip install -e .[dev]
   ```

2. **Create a branch for your changes**

   ```bash
   git checkout -b bug/some-bug
   # or
   git checkout -b feature/some-feature
   ```

3. **Add your recommended changes and ensure all tests pass, then commit your changes:**

   Ensure your tests pass locally before pushing to your remote branch where GitHub Actions will launch CI services to build the package, run the test suite, and evaluate code coverage. To do this, ensure that `pytest` has been installed, then navigate to the root of your cloned directory and simply execute `pytest` in the terminal.

   ```bash
   git add <my-file-name>
   git commit -m '<my short message>'
   pytest
   ```

   Changes to the documentation can be made in the `docs/` directory. To view your changes, ensure you have the development dependencies installed and run the following from the `docs/` directory:

   ```bash
   sphinx-build -b html . _build/html
   ```

   This will generate your new documentation in a directory named `docs/_build/html`. You can open the `index.html` in your browser to view the documentation site locally. If your changes are merged into the main branch of **geopath**, changes in your documentation will go live as well.

4. **Push your changes to the remote**

   ```bash
   git push origin <my-branch-name>
   ```

5. **Submit a pull request** with the following information:

   - **Purpose**: The reason for your pull request in short
   - **Summary**: A description of the environment you are using (OS, Python version, etc.), logic, any caveats, and a summary of changes that were made.

6. If approved, your pull request will be merged into the main branch by a **geopath** admin and a release will be conducted subsequently. **geopath** uses [semantic versioning](https://semver.org/) for versioned releases.