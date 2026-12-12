"""HDF5 Reader component for Run Data Store assets."""

from __future__ import annotations

import json
from typing import Any

from HDF5Writer import _load_h5py
from RunFolder import RunFolder


class HDF5Reader:
	"""Read raw or analyzed assets from a RunFolder HDF5 file."""

	def read_run(self, folder: RunFolder) -> dict[str, Any]:
		"""Read D-01 metadata and all stored assets for a run."""
		h5py = _load_h5py()
		if not folder.hdf5_path.exists():
			raise FileNotFoundError(f"no HDF5 data exists for run '{folder.run_id}'")
		with h5py.File(folder.hdf5_path, "r") as hdf:
			assets: dict[str, Any] = {
				"runId": str(hdf.attrs["runId"]),
				"raw": bool(hdf.attrs["raw"]),
				"D-01": _decode(hdf["metadata"]["D-01"][()]),
			}
			for name, dataset in hdf["assets"].items():
				assets[name] = json.loads(_decode(dataset[()]))
		return assets

	def print_run(self, folder: RunFolder) -> dict[str, Any]:
		"""Read a run and print every stored asset for inspection."""
		values = self.read_run(folder)
		print(json.dumps(values, indent=2))
		return values


def _decode(value: Any) -> str:
	"""Convert an HDF5 string scalar to ordinary Python text."""
	return value.decode("utf-8") if isinstance(value, bytes) else str(value)
