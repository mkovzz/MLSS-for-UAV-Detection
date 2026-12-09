"""HDF5 Writer component for Run Data Store assets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from RunFolder import RunFolder


class HDF5Writer:
	"""Persist run assets in HDF5 files owned by RunFolder instances."""

	def write_raw(self, folder: RunFolder, assets: Mapping[str, Any]) -> Path:
		"""Write raw D-02, D-04, D-06, and D-09 assets for a run."""
		required = {"D-02", "D-04", "D-06", "D-09"}
		missing = required.difference(assets)
		if missing:
			raise ValueError(f"raw run is missing assets: {', '.join(sorted(missing))}")
		return self._write(folder, assets, raw=True)

	def write_analyzed(self, folder: RunFolder, d07: Mapping[str, Any]) -> Path:
		"""Replace raw HDF5 data with one analyzed D-07 asset."""
		required = {"D-02", "D-04", "D-06", "D-09", "R1", "R2", "R3"}
		missing = required.difference(d07)
		if missing:
			raise ValueError(f"analyzed D-07 is missing fields: {', '.join(sorted(missing))}")
		return self._write(folder, {"D-07": d07}, raw=False)

	def _write(self, folder: RunFolder, assets: Mapping[str, Any], raw: bool) -> Path:
		"""Write JSON-compatible assets to a temporary HDF5 file and replace the old file."""
		h5py = _load_h5py()
		folder.path.mkdir(parents=True, exist_ok=True)
		temporary_path = folder.hdf5_path.with_suffix(".tmp.h5")
		with h5py.File(temporary_path, "w") as hdf:
			hdf.attrs["runId"] = folder.run_id
			hdf.attrs["raw"] = raw
			hdf.attrs["format"] = "RunDataStore-json-assets-v1"
			metadata = hdf.create_group("metadata")
			metadata.create_dataset("D-01", data=folder.d01)
			asset_group = hdf.create_group("assets")
			for name, value in assets.items():
				asset_group.create_dataset(name, data=json.dumps(value, separators=(",", ":")))
		temporary_path.replace(folder.hdf5_path)
		folder.raw = raw
		return folder.hdf5_path


def _load_h5py():
	"""Load h5py lazily so other Run Data Store commands can show useful errors."""
	try:
		import h5py
	except ImportError as error:
		raise RuntimeError("Run Data Store requires h5py; install dependencies with 'python -m pip install -r requirements.txt'") from error
	return h5py
