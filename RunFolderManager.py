"""Run Folder Manager component."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from RunFolder import RunFolder


class RunFolderManager:
	"""Own the run-ID to RunFolder map and persist the full run list."""

	def __init__(self, root: Path | None = None) -> None:
		"""Load or initialize RunFolder instances below the data-store root."""
		workspace = root or Path(__file__).resolve().parent
		self.root = workspace / "run-data"
		self.metadata_path = self.root / "run-folders.json"
		self.root.mkdir(parents=True, exist_ok=True)
		self._folders: dict[str, RunFolder] = {}
		self._load()

	def create_run_folder(self, run_id: str, d01: str) -> RunFolder:
		"""Create and register a non-singleton RunFolder for a run ID."""
		if run_id in self._folders:
			raise ValueError(f"run folder already exists for '{run_id}'")
		folder = RunFolder(run_id, self.root / run_id, d01)
		folder.path.mkdir(parents=True, exist_ok=False)
		folder.write_d01()
		self._folders[run_id] = folder
		self._save()
		return folder

	def get_run_folder(self, run_id: str) -> RunFolder:
		"""Return the RunFolder registered for a run ID."""
		try:
			return self._folders[run_id]
		except KeyError as error:
			raise KeyError(f"unknown run ID '{run_id}'") from error

	def list_run_ids(self) -> list[str]:
		"""Return all known run IDs in creation order."""
		return list(self._folders)

	def list_run_folders(self) -> list[RunFolder]:
		"""Return all managed RunFolder instances."""
		return list(self._folders.values())

	def mark_analyzed(self, run_id: str) -> RunFolder:
		"""Mark a raw run folder as analyzed and persist the metadata."""
		folder = self.get_run_folder(run_id)
		folder.raw = False
		self._save()
		return folder

	def update_folder(self, folder: RunFolder) -> None:
		"""Persist changes made to a managed RunFolder."""
		if self._folders.get(folder.run_id) is not folder:
			raise ValueError(f"run folder '{folder.run_id}' is not managed")
		self._save()

	def _load(self) -> None:
		"""Reconstruct the run-folder map from metadata after startup."""
		if not self.metadata_path.exists():
			return
		try:
			values = json.loads(self.metadata_path.read_text(encoding="utf-8"))
		except (OSError, json.JSONDecodeError):
			return
		if isinstance(values, list):
			for value in values:
				if isinstance(value, dict) and "runId" in value:
					folder = RunFolder.from_metadata(value)
					self._folders[folder.run_id] = folder

	def _save(self) -> None:
		"""Atomically persist all managed RunFolder metadata."""
		values: list[dict[str, Any]] = []
		for folder in self._folders.values():
			metadata = folder.as_metadata()
			metadata["updatedAt"] = datetime.now(timezone.utc).isoformat()
			values.append(metadata)
		temporary = self.metadata_path.with_suffix(".tmp")
		temporary.write_text(json.dumps(values, indent=2) + "\n", encoding="utf-8")
		temporary.replace(self.metadata_path)
