# OpenML CLI

A command-line interface for OpenML.

## Installation

```bash
pip install -e .
```

## Usage

### General

```bash
openml --help
openml --version
openml version
```

### Flows

```bash
openml flows list --tag sklearn --size 10
openml flows info 12345
openml flows search "random forest" --verbose
```

### Datasets

```bash
openml datasets list --status active --size 5
openml datasets info 61
openml datasets search iris
```

### Tasks

```bash
openml tasks list --task-type 1 --size 10
openml tasks info 12345
openml tasks search "classification"
```

## Development

### Setup

```bash
pip install -e ".[dev]"
```

### Running Tests

```bash
pytest
```

## License

BSD-3-Clause
