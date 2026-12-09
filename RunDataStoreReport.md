# Run Data Store Session Report

## Overview

The Run Data Store subsystem was implemented as a top-level Python subsystem alongside Backend Controls. It supports run registration, raw data ingestion, HDF5 persistence, run listing, run reading, and post-run analysis.

## Architecture Changes

Backend Controls and Run Data Store are peer top-level subsystems in one Python process. PythonLauncher initializes the Run Data Store singleton before starting Backend Controls. Backend Controls owns:

- `ConfigValidator`
- `RunRegistry`
- `RunController`
- `StatusPublisher`
- `CommandInterface`

RunDataStore owns its own writer, reader, folder manager, and analysis components. The singleton is accessible throughout the process through `RunDataStore.instance()`.

## Run Registration

`RunRegistry` communicates new run information to `RunDataStore` through a callback. When a run is created:

- A unique run ID is generated.
- The unchanged D-01 configuration is passed to the Run Data Store.
- A corresponding run folder is created.
- Run metadata is persisted in the run registry and Run Data Store metadata.

The D-01 document is retained exactly as supplied.

## Run Data Store Components

The Run Data Store contains:

- `RunDataStore.py`
- `RunFolder.py`
- `RunFolderManager.py`
- `HDF5Writer.py`
- `HDF5Reader.py`
- `DummyDataLoaderAndSummaryWriter`

Responsibilities are separated as follows:

### `RunFolder`

Represents one run and stores the run ID, run directory, D-01, raw/analyzed state, and HDF5 filename.

### `RunFolderManager`

Manages run folder creation, lookup, metadata persistence, raw/analyzed state transitions, and run ID listing.

### `HDF5Writer`

Provides raw HDF5 writing, analyzed HDF5 writing, atomic replacement through a temporary HDF5 file, and JSON serialization of structured assets inside HDF5 datasets.

### `HDF5Reader`

Provides HDF5 loading, D-01 retrieval, asset retrieval, raw/analyzed state retrieval, and formatted output for the `read` command.

## Data Ownership

The agreed data ownership contract is reflected in the implementation:

- The Physics Engine produces only D-02.
- The Environment Model produces D-04, D-06, and D-09.
- The Run Data Store persists these assets together as raw run data.

The dummy Environment Model supplies D-04 link state, D-06 satellite-perceived events, and D-09 ground-truth events.

## Raw Run Storage

Before analysis, a run is stored with these top-level HDF5 assets:

```text
D-02
D-04
D-06
D-09
```

HDF5 metadata also includes the run ID, raw state, unchanged D-01, and a storage format identifier.

A raw run can be inspected with:

```text
read <runId>
```

## Analysis Storage

The analysis flow uses D-07 as the analyzed aggregate. After:

```text
startanalysis <runId>
```

the raw HDF5 file is atomically replaced with a file containing one top-level analyzed asset:

```text
D-07
```

The D-07 payload contains:

```text
D-09
D-06
D-04
D-02
R1
R2
R3
```

The source assets remain nested inside D-07 rather than existing as separate top-level HDF5 assets. The current dummy values are `R1 = 1`, `R2 = 2`, and `R3 = 3`.

## Terminal Commands

Backend Controls exposes these Run Data Store commands at startup:

```text
list
read <runId>
startanalysis <runId>
```

Behavior:

- `list` prints available run IDs.
- `read <runId>` prints the stored raw or analyzed run contents.
- `startanalysis <runId>` performs analysis silently.
- `startanalysis` prints only applicable errors through the command interface.
- `read` is the only command that prints the full stored data payload.
- Attempting to analyze an already analyzed run produces an error.

## Python Launcher Improvements

`PythonLauncher.py` selects the repository Python environment when available. Interpreter selection order is:

1. `PYTHON_LAUNCHER_EXECUTABLE`
2. `.venv/Scripts/python.exe`
3. `.venv/bin/python.exe`
4. `.venv/bin/python`
5. The current system Python interpreter

The launcher prints the selected interpreter, initializes the RunDataStore singleton, and starts the Python subsystems from the repository root. If another interpreter starts the launcher, it re-executes itself with the repository virtual-environment interpreter before importing the subsystems. This prevents dependencies from being resolved from a different global Python installation.

## Python Version and Requirements

The supported development environment uses Python 3.12. The verified environment used Python 3.12.10 with the repository virtual environment located at `.venv`.

Install the Python dependency from the repository root with:

```powershell
python -m pip install -r requirements.txt
```

The current `requirements.txt` contains:

```text
h5py>=3.8
```

`h5py` is required for raw and analyzed HDF5 storage. The launcher prefers `.venv\Scripts\python.exe` on Windows and also supports the `.venv\bin` layouts used by other environments. The active interpreter can be confirmed with:

```powershell
python --version
```

The launcher also verifies the selected interpreter by re-executing itself when necessary, so the Python process running Backend Controls and Run Data Store is the same process environment where `h5py` is installed.

## Documentation and Compatibility Work

Subsystem documentation was converted to structured Python docstrings and structured C++ documentation blocks where applicable. The implementation also includes lazy loading of `h5py`, clear dependency error messages, atomic HDF5 replacement, Python type annotations, and dataclasses for structured dummy data.

## Validation Completed

Validation included:

- Python compilation of the Run Data Store modules
- Import and integration checks
- Backend Controls startup checks
- Run registration callback checks
- Raw HDF5 storage checks
- Analysis-path checks
- Confirmation that analyzed storage uses only top-level D-07
- Confirmation that `startanalysis` no longer prints the raw payload
- Confirmation that `read` remains the data-output command
- Confirmation that the repository virtual environment uses Python 3.12.10
- Confirmation that `h5py 3.16.0` loads from the repository virtual environment

## Final Run Data Store Flow

```text
D-01 loaded
	|
	v
RunRegistry creates run ID
	|
	v
RunDataStore creates run folder
	|
	v
Physics Engine produces D-02
Environment Model produces D-04, D-06, D-09
	|
	v
Raw HDF5 stores D-02, D-04, D-06, D-09
	|
	v
read <runId> displays raw data
	|
	v
startanalysis <runId> runs silently
	|
	v
Raw HDF5 is replaced with analyzed D-07
	|
	v
read <runId> displays D-07 with nested source assets and R1/R2/R3
```
