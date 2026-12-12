"""Domain object representing one Run Data Store folder."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


@dataclass
class RunFolder:
	"""Container metadata for one run and its persisted data assets."""

	run_id: str
	path: Path
	d01: str
	raw: bool = True
	hdf5_filename: str = "run-data.h5"

	@property
	def hdf5_path(self) -> Path:
		"""Return the HDF5 file path for this run."""
		return self.path / self.hdf5_filename

	def as_metadata(self) -> dict[str, Any]:
		"""Serialize folder metadata for RunFolderManager persistence."""
		return {
			"runId": self.run_id,
			"path": str(self.path),
			"d01": self.d01,
			"raw": self.raw,
			"hdf5Filename": self.hdf5_filename,
		}

	@classmethod
	def from_metadata(cls, metadata: dict[str, Any]) -> "RunFolder":
		"""Reconstruct a run folder from persisted manager metadata."""
		return cls(
			run_id=str(metadata["runId"]),
			path=Path(str(metadata["path"])),
			d01=str(metadata.get("d01", "")),
			raw=bool(metadata.get("raw", True)),
			hdf5_filename=str(metadata.get("hdf5Filename", "run-data.h5")),
		)

	def write_d01(self) -> None:
		"""Write the unchanged D-01 text alongside the HDF5 data."""
		self.path.mkdir(parents=True, exist_ok=True)
		(self.path / "D-01.json").write_text(self.d01, encoding="utf-8")

	def d01_document(self) -> dict[str, Any]:
		"""Return D-01 as a parsed object for metadata consumers."""
		value = json.loads(self.d01)
		return value if isinstance(value, dict) else {}
