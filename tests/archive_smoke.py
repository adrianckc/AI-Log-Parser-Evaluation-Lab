"""Create a source ZIP from HEAD and exercise it from an isolated, fresh directory."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from log_parser_lab import __version__


def check_archive():
    tag = "v" + __version__
    prefix = f"AI-Log-Parser-Evaluation-Lab-{tag}"
    archive = Path(os.environ["RUNNER_TEMP"]) / (prefix + "-source.zip")
    revision = os.environ["GITHUB_SHA"]
    subprocess.run(["git", "archive", "--format=zip", "--prefix=" + prefix + "/",
                    "-o", str(archive), revision], cwd=root, check=True)
    with TemporaryDirectory(prefix="lab archive ") as directory:
        dest = Path(directory) / prefix
        with ZipFile(archive) as bundle:
            bundle.extractall(directory)
        py = [sys.executable, "-B", "-W", "error"]

        def run(*args):
            subprocess.run([*py, *args], cwd=dest, check=True, timeout=180)

        run("-m", "log_parser_lab", "--output", "new-baseline.json")
        run("-m", "log_parser_lab.replay", "model-results-final.json")
        run("-m", "log_parser_lab.report", "new-baseline.json", "model-results-final.json",
            "--output", "new-report.html")
        if (dest / "new-report.html").read_bytes() != (dest / "review-report.html").read_bytes():
            raise ValueError("release report differs from offline regeneration")
        run("-I", "validation/jvm/run.py", "--repo", ".", "--check", "--out",
            str(Path(directory) / "from-zip.json"))
        # Use the same interpreter and fixture tree as an end user's checkout.
        gui = [*py, "-c", "import runpy; runpy.run_path('tests/gui_smoke.py', run_name='__main__')"]
        if sys.platform == "linux":
            gui = ["xvfb-run", "-a", *gui]
        subprocess.run(gui, cwd=dest, check=True, timeout=60)
    print("Clean ZIP passed", archive.name, hashlib.sha256(archive.read_bytes()).hexdigest())


if __name__ == "__main__":
    check_archive()
