"""Top-level launcher for the Python subsystem hierarchy."""

from __future__ import annotations

from pathlib import Path
import os
import sys

from BackendControls import BackendControls
from RunDataStore import RunDataStore


def _python_executable(root: Path) -> Path:
	"""Return the repository virtual-environment interpreter when available."""
	configured = os.environ.get("PYTHON_LAUNCHER_EXECUTABLE")
	if configured:
		return Path(configured)

	venv_candidates = (
		root / ".venv" / "Scripts" / "python.exe",
		root / ".venv" / "bin" / "python.exe",
		root / ".venv" / "bin" / "python",
	)
	return next((candidate for candidate in venv_candidates if candidate.exists()), Path(sys.executable))


def main() -> int:
	"""Launch all non-physics Python subsystems in one process."""
	root = Path(__file__).resolve().parent
	python_executable = _python_executable(root).resolve()
	current_executable = Path(sys.executable).resolve()
	if python_executable != current_executable:
		print(f"[PythonLauncher] restarting with {python_executable}", flush=True)
		os.execv(str(python_executable), [str(python_executable), str(Path(__file__).resolve()), *sys.argv[1:]])
	RunDataStore.initialize(root)
	print("[PythonLauncher] RunDataStore singleton initialized", flush=True)
	return BackendControls(root).run()


if __name__ == "__main__":
	raise SystemExit(main())
