"""Execute one phase of learning notebooks using isolated kernels."""

import argparse
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import nbformat
from jupyter_client.kernelspec import KernelSpecManager
from nbclient import NotebookClient
from nbclient.exceptions import DeadKernelError

from retainiq.analysis.dataset import DATA_DIR, ROOT


def run(phase=3):
    source_dir = ROOT / "notebooks"
    first, last, directory = {3: (1, 8, "eda"), 4: (9, 15, "ml"), 5: (16, 22, "bi")}[phase]
    output = DATA_DIR / "reports" / directory / "notebooks"
    output.mkdir(parents=True, exist_ok=True)
    sources = [path for number in range(first, last + 1) for path in sorted(source_dir.glob(f"{number:02d}_*.ipynb"))]
    if len(sources) != last - first + 1:
        raise ValueError(f"Expected all Phase {phase} notebooks.")
    if phase == 4 and not os.environ.get("RETAINIQ_ML_VERSION"):
        raise ValueError("Set RETAINIQ_ML_VERSION to the frozen registry version before running Phase 4 notebooks.")
    with TemporaryDirectory() as scratch:
        kernel_dir = Path(scratch) / "retainiq-analysis"
        kernel_dir.mkdir()
        (kernel_dir / "kernel.json").write_text(json.dumps({
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "RetainIQ analysis", "language": "python",
        }), encoding="utf-8")
        kernel_env = {
            **os.environ, "MPLBACKEND": "Agg", "IPYTHONDIR": str(Path(scratch) / "ipython"),
            "MPLCONFIGDIR": str(Path(scratch) / "mpl"),
        }
        for key in ("DATABASE_URL", "RETAINIQ_TEST_ADMIN_DSN", "RETAINIQ_BI_REFERENCE_KEY"):
            kernel_env.pop(key, None)
        manager = KernelSpecManager(kernel_dirs=[scratch])
        for source in sources:
            for attempt in range(2):
                notebook = nbformat.read(source, as_version=4)
                nbformat.validate(notebook)
                client = NotebookClient(notebook, kernel_name="retainiq-analysis", timeout=120,
                                        startup_timeout=35, resources={"metadata": {"path": str(source_dir)}})
                client.create_kernel_manager().kernel_spec_manager = manager
                try:
                    client.execute(env=kernel_env)
                    break
                except (AssertionError, DeadKernelError):
                    started = any(cell.get("execution_count") is not None
                                  for cell in notebook.cells if cell.cell_type == "code")
                    if started or attempt:
                        raise
                    print(f"Retrying kernel startup for {source.name}", flush=True)
            nbformat.write(notebook, output / source.name)
            print(f"Executed {source.name}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", type=int, choices=(3, 4, 5), default=3)
    run(parser.parse_args().phase)
