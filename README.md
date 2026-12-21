# checkenv

[![PyPI](https://img.shields.io/pypi/v/checkenv?style=flat-square)](https://pypi.org/project/checkenv)
[![Python versions](https://img.shields.io/pypi/pyversions/checkenv?style=flat-square)](https://pypi.org/project/checkenv)
[![Wheel](https://img.shields.io/pypi/wheel/checkenv?style=flat-square)](https://pypi.org/project/checkenv)
[![CircleCI](https://img.shields.io/circleci/build/github/kylecaston/checkenv/main?style=flat-square&logo=circleci)](https://circleci.com/gh/kylecaston/checkenv)
[![PyPI - Downloads](https://img.shields.io/pypi/dm/checkenv?style=flat-square)](https://pypistats.org/packages/checkenv)
[![PyPI - License](https://img.shields.io/pypi/l/checkenv?style=flat-square)](https://opensource.org/licenses/MIT)
[![Coverage Status](https://coveralls.io/repos/github/kylecaston/checkenv/badge.svg?branch=main)](https://coveralls.io/github/kylecaston/checkenv?branch=main)
[![Snyk security](https://snyk.io/test/github/kylecaston/checkenv/badge.svg)](https://snyk.io/test/github/kylecaston/checkenv)
[![Code style: Ruff](https://img.shields.io/badge/code%20style-ruff-46a2f1?style=flat-square)](https://docs.astral.sh/ruff/)
[![Typing: typed](https://img.shields.io/badge/typing-typed-2f80ed?style=flat-square)](https://typing.python.org/en/latest/spec/distributing.html)
[![Maintenance](https://img.shields.io/badge/maintenance-active-brightgreen?style=flat-square)](https://github.com/kylecaston/checkenv)

A modern best-practice is to [store your application's configuration in environmental variables](http://12factor.net/config).  This allows you to keep all config data outside of your repository, and store it in a standard, system-agnostic location.  Modern build/deploy/development tools make it easier to manage these variables per-host, but they're still often undocumented, and can lead to bugs when missing.

This module lets you define all the environmental variables your application relies on in an `env.json` file.  It then provides a method to check for these variables at application launch, and print a help screen if any are missing.

Inspired from the popular npm package, [checkenv](https://www.npmjs.com/package/checkenv).

## Project Status
`checkenv` 2.x requires Python 3.11 or newer. CircleCI tests Python 3.11 through 3.15. Legacy 1.x releases remain available on PyPI for older interpreters.

Maintenance now includes Ruff linting and formatting checks, package build validation, Twine validation before publish, Snyk dependency scanning, Dependabot updates, and automated PyPI publishing from tagged CircleCI builds.

## Usage
Create an [`env.json` file](#configuration) in the directory where you start your application. Install the library from [PyPI](https://pypi.org/project/checkenv/).
```bash
pip install checkenv
```

For the maintained 2.x line, use Python 3.11 or newer. If you need Python 2.7 or older Python 3 releases, pin to `checkenv<2`.

Call `check()` when your application starts.

```python
from checkenv import check

check()
```

By default, `checkenv` will print a pretty error message and call `sys.exit()` if any required variables are missing. It will also print an error message if optional variables are missing, but will not exit the process.

![Screenshot](https://raw.githubusercontent.com/kylecaston/checkenv/main/docs/usage.png)

Pass `filename` to use a different file. Relative paths resolve from the current working directory. Absolute paths also work.

Set `raise_exception=True` to handle errors in your application. Use `no_output=True` to suppress checkenv's console output.

```python
from checkenv import check
from checkenv.exceptions import CheckEnvException

try:
    check(raise_exception=True, no_output=True)
except CheckEnvException as error:
    print("Missing variables", ", ".join(error.missing))
```

With `raise_exception=True`, the exception depends on what went wrong.

* `checkenv.exceptions.CheckEnvException` lists unset variables in `missing` and `optional` when required variables are missing.
* `json.JSONDecodeError` indicates malformed JSON.
* `UnicodeDecodeError` indicates invalid UTF-8.
* `jsonschema.exceptions.ValidationError` means the JSON does not match the configuration schema.
* `OSError` means the file could not be opened or read.

## Configuration
Your JSON file should define the environmental variables as keys, and either a boolean (required) as the value, or a configuration object with any of the options below.

### JSON
```json
{
  "ENVIRONMENT": {
    "description": "This defines the current environment"
  },
  "PORT": {
    "description": "This is the port the API server will run on",
    "default": 3000
  },
  "PYTHON_PATH": true,
  "DEBUG": {
    "required": false,
    "description": "If set, enables additional debug messages"
  }
}
```

### Object Properties
* `required` - Defines whether or not this variable is required. By default, all variables are required, so you must explicitly set them to optional by setting this to `false`.
* `description` - Describes the variable and how it should be used. Useful for new developers setting up the project, and is printed in the error output if present.
* `default` - Defines the default value to use if variable is unset. Implicitly sets `required` to `false` regardless of any specified value.

## Change Log
### 2.0.1
* Added Python 3.15 to the test matrix while retaining Python 3.11 support.
* Made malformed JSON and invalid UTF-8 respect the error handling and output options.
* Fixed stale results when reusing a checker or reloading a configuration file.
* Kept console colors local to checkenv so importing it leaves application streams unchanged.
* Included test fixtures in the source distribution and updated build and development dependencies.

### 2.0.0 - Modern Python Maintenance Release
`checkenv` is back under active maintenance. This release keeps the public API small and familiar, but refreshes the project for the current Python ecosystem and tightens a few behaviors that were surprising in older releases.

Breaking changes:
* Dropped support for Python 2.7 and end-of-life Python 3 versions; `checkenv` now requires Python 3.11+
* Removed the `future` compatibility dependency
* Failed checks now exit with status code `1` instead of a successful exit
* Unknown object properties in `env.json` entries are now rejected

Maintenance and security:
* Moved packaging metadata to `pyproject.toml`
* Added inline type metadata for type-aware editors and downstream users
* Added Ruff linting/formatting gates, package build validation, and a supported Python version matrix in CircleCI
* Raised package test coverage to 100% and added a coverage floor to prevent regressions
* Added Dependabot configuration and security reporting policy
* Constrained Snyk-reported vulnerable transitive development dependencies above fixed versions
* Added automated PyPI publishing from tagged CircleCI builds

Bug fixes:
* Fixed default handling for falsy values such as `0` and `false`
* Treat explicitly empty environment variables as set

### 1.2.0
* Added ability for `check()` to throw exceptions instead of killing the running process with `raise_exception=True`
* Added ability to silence all output to `stdout` with `no_output=True`
* Updated documentation with the `filename` parameter feature that allows you to specify an input JSON file with a different name than `env.json`
* Updated README.md with usage instructions for these new features
* Increased code coverage to 95%+

### 1.1.0
* Expanded supported Python interpreter versions - `checkenv` now supports Python versions 2.7, 3.5, 3.6, 3.7, and 3.8.
* Refactored the code with classes - although this does not add additional functionality, the code is cleaner, easier to understand, and better documented for future improvements
* Added tests with `pytest` and `tox`
* Every pushed branch undergoes automated testing with CircleCI 
* Started tracking code coverage percentage and currently hovering around ~50% (to be improved)

### 1.0.0
* Initial release
