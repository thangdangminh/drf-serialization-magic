# Reporting bugs
Please use [GitHub][github] to raise any bugs or feature requests.

# Contributing guidelines
To contribute to DRF Serialization Magic, please do the following steps:

* Clone the repository
* Ensure your changes are Flake8 compliant
* Provide tests to support your changes
* Ensure all tests pass by calling `pytest`, or
  [`tox`](http://tox.readthedocs.org/en/latest/) to run tests across all
  supported environments
* Ensure the documentation remains up to date
* Open a pull request on [Github][github], referencing the relevant issue
  that your work fixes


[github]: https://github.com/tkppro/drf-serialization-magic

# Running the tests

```bash
$ pip install -r requirements-dev.txt
$ pytest
```

# Releasing

* Bump `__version__` in `drf_serialization_magic/__init__.py` and update `CHANGELOG.md`
* Build and upload the package:

```bash
$ python -m build
$ twine check dist/*
$ twine upload dist/*
```

* Tag the version: `git tag -a <version> -m 'version <version>' && git push --tags`
