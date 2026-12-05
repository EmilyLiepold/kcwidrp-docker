"""Container smoke test: architecture, install provenance, patches and PNG export."""
import json
import os
import platform
import sys
import tempfile
from importlib.metadata import distribution
from pathlib import Path

from bokeh.client import pull_session
from bokeh.io.webdriver import webdriver_control
from bokeh.plotting import figure
from kcwidrp.primitives.kcwi_file_primitives import get_master_name
from kcwidrp.core.kcwi_plotting import save_plot

arch, commit = sys.argv[1:]
assert platform.machine() == {"amd64": "x86_64", "arm64": "aarch64"}[arch]
dist = distribution("kcwidrp")
source = json.loads(dist.read_text("direct_url.json"))
assert source["url"] == "https://github.com/Keck-DataReductionPipelines/KCWI_DRP.git", source
assert source["vcs_info"]["commit_id"] == commit, source
assert pull_session.__module__ == "sitecustomize"
assert get_master_name(["frame.fits"], "MBIAS") == "frame_mbias.fits"

with tempfile.TemporaryDirectory() as directory:
    old_cwd = Path.cwd()
    try:
        os.chdir(directory)
        Path("plots").mkdir()
        plot = figure(width=240, height=120)
        plot.line([0, 1], [0, 1])
        # Exercise KCWI's default path: don't supply a Selenium driver.
        save_plot(plot, filename="test.png")
        assert Path("plots/test.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    finally:
        webdriver_control.reset()
        os.chdir(old_cwd)
print(f"KCWI source {commit}, Python version {dist.version}; default PNG export passed on {arch}")
