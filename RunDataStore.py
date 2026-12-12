"""Composition root and terminal interface for the Run Data Store subsystem."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping

from HDF5Reader import HDF5Reader
from HDF5Writer import HDF5Writer
from RunFolder import RunFolder
from RunFolderManager import RunFolderManager


@dataclass(frozen=True)
class LinkStateDummy:
	"""Dummy D-04 satellite or ground-station link state."""

	source_id: str = "SAT-1"
	target_id: str = "GS-1"
	link_exists: bool = True
	range_km: int = 400
	delay_ms: int = 2
	margin_db: int = 10
	data_rate_mbps: int = 100


@dataclass(frozen=True)
class EventLogDummy:
	"""Dummy event entry shared by the D-06 and D-09 log structures."""

	event_type: str = "detection"
	entity_id: str = "SAT-1"
	time_s: int = 0
	details: str = "dummy event"


@dataclass(frozen=True)
class SatelliteEventLogDummy:
	"""Dummy D-06 log representing what satellites believed occurred."""

	events: tuple[EventLogDummy, ...] = (EventLogDummy(),)


@dataclass(frozen=True)
class GroundTruthLogDummy:
	"""Dummy D-09 log representing what actually occurred."""

	events: tuple[EventLogDummy, ...] = (EventLogDummy(details="dummy ground truth event"),)


@dataclass(frozen=True)
class EnvironmentModelDummy:
	"""Supply structured dummy D-04, D-06, and D-09 environment assets."""

	link_state: LinkStateDummy = LinkStateDummy()
	event_log: SatelliteEventLogDummy = SatelliteEventLogDummy()
	ground_truth_log: GroundTruthLogDummy = GroundTruthLogDummy()

	def as_assets(self) -> dict[str, Any]:
		"""Return dummy environment data keyed by D-04, D-06, and D-09."""
		return {
			"D-04": asdict(self.link_state),
			"D-06": asdict(self.event_log),
			"D-09": asdict(self.ground_truth_log),
		}


class DummyDataLoaderAndSummaryWriter:
	"""Read raw assets, print them, and produce one analyzed D-07 aggregate."""

	def __init__(self, reader: HDF5Reader) -> None:
		"""Create the dummy analysis component with an HDF5 reader."""
		self.reader = reader

	def start_analysis(self, folder: RunFolder) -> dict[str, Any]:
		"""Read raw assets and return one D-07 aggregate with constant R1, R2, and R3."""
		values = self.reader.read_run(folder)
		if not values["raw"]:
			raise ValueError(f"run '{folder.run_id}' is already analyzed")
		raw_assets = {name: values[name] for name in ("D-02", "D-04", "D-06", "D-09")}
		return {
			"D-09": raw_assets["D-09"],
			"D-06": raw_assets["D-06"],
			"D-04": raw_assets["D-04"],
			"D-02": raw_assets["D-02"],
			"R1": 1,
			"R2": 2,
			"R3": 3,
		}


class RunDataStore:
	"""Singleton composition root for the Run Data Store subsystem."""

	_instance: RunDataStore | None = None

	@classmethod
	def initialize(cls, root: Path | None = None) -> RunDataStore:
		"""Create the process-wide Run Data Store instance if needed."""
		if cls._instance is None:
			cls._instance = cls(root)
		return cls._instance

	@classmethod
	def instance(cls) -> RunDataStore:
		"""Return the initialized process-wide Run Data Store instance."""
		if cls._instance is None:
			return cls.initialize()
		return cls._instance

	def __init__(self, root: Path | None = None) -> None:
		"""Instantiate the writer, manager, reader, and dummy analysis components."""
		if self.__class__._instance is not None:
			raise RuntimeError("RunDataStore is a singleton; use RunDataStore.instance()")
		self.__class__._instance = self
		self.root = root or Path(__file__).resolve().parent
		self.hdf5_writer = HDF5Writer()
		self.run_folder_manager = RunFolderManager(self.root)
		self.hdf5_reader = HDF5Reader()
		self.dummy_analysis = DummyDataLoaderAndSummaryWriter(self.hdf5_reader)

	def register_run(self, run_id: str, d01: str) -> RunFolder:
		"""Create the RunFolder requested by Run Registry and retain D-01 unchanged."""
		return self.run_folder_manager.create_run_folder(run_id, d01)

	def receive_raw_run(
		self,
		run_id: str,
		d01: str,
		d02: Any,
		d04: Any,
		d06: Any,
		d09: EnvironmentModelDummy | Mapping[str, Any],
	) -> RunFolder:
		"""Persist D-02 and environment-provided D-04, D-06, and D-09."""
		folder = self.run_folder_manager.get_run_folder(run_id)
		if folder.d01 != d01:
			raise ValueError(f"D-01 does not match the registered run '{run_id}'")
		environment = d09.as_assets() if isinstance(d09, EnvironmentModelDummy) else {
			"D-04": d04,
			"D-06": d06,
			"D-09": dict(d09),
		}
		try:
			assets = {"D-02": d02, **environment}
			self.hdf5_writer.write_raw(folder, assets)
		except Exception:
			raise
		self.run_folder_manager.update_folder(folder)
		return folder

	def start_analysis(self, run_id: str) -> RunFolder:
		"""Run dummy analysis and replace raw HDF5 data with analyzed D-07."""
		folder = self.run_folder_manager.get_run_folder(run_id)
		d09 = self.dummy_analysis.start_analysis(folder)
		self.hdf5_writer.write_analyzed(folder, d09)
		self.run_folder_manager.mark_analyzed(run_id)
		return folder

	def read_run(self, run_id: str) -> dict[str, Any]:
		"""Read and print one run by run ID."""
		return self.hdf5_reader.print_run(self.run_folder_manager.get_run_folder(run_id))

	def list_runs(self) -> list[str]:
		"""Print and return all run IDs known to the manager."""
		run_ids = self.run_folder_manager.list_run_ids()
		print("Run IDs:")
		for run_id in run_ids:
			print(f"  {run_id}")
		return run_ids

	def command_loop(self) -> None:
		"""Run the terminal commands for listing, reading, and analyzing runs."""
		print("[RunDataStore] HDF5Writer, RunFolderManager, and HDF5Reader active", flush=True)
		self.list_runs()
		print("Commands: list | read <runId> | startanalysis <runId> | quit")
		for line in iter(input, ""):
			parts = line.split()
			if not parts:
				continue
			try:
				if parts[0] == "list":
					self.list_runs()
				elif parts[0] == "read" and len(parts) == 2:
					self.read_run(parts[1])
				elif parts[0] == "startanalysis" and len(parts) == 2:
					self.start_analysis(parts[1])
				elif parts[0] in {"quit", "exit"}:
					break
				else:
					print("usage: list | read <runId> | startanalysis <runId> | quit")
			except (KeyError, FileNotFoundError, RuntimeError, ValueError) as error:
				print(f"[RunDataStore] {error}")


def main() -> int:
	"""Start the Run Data Store composition root."""
	try:
		RunDataStore().command_loop()
	except (EOFError, KeyboardInterrupt):
		print()
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
