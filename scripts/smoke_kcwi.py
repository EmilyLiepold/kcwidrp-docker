"""Container smoke test: architecture, install provenance, patches and PNG export."""
import json
import platform
import sys
import tempfile
from importlib.metadata import distribution
from pathlib import Path

from bokeh.client import pull_session
from bokeh.io import export_png
from bokeh.plotting import figure
from kcwidrp.primitives.kcwi_file_primitives import get_master_name
from selenium import webdriver

arch, commit = sys.argv[1:]
assert platform.machine() == {"amd64": "x86_64", "arm64": "aarch64"}[arch]
dist = distribution("kcwidrp")
source = json.loads(dist.read_text("direct_url.json"))
assert source["url"] == "https://github.com/Keck-DataReductionPipelines/KCWI_DRP.git", source
assert source["vcs_info"]["commit_id"] == commit, source
assert pull_session.__module__ == "sitecustomize"
assert get_master_name(["frame.fits"], "MBIAS") == "frame_mbias.fits"

with tempfile.TemporaryDirectory() as directory:
    png = Path(directory) / "test.png"
    plot = figure(width=240, height=120)
    plot.line([0, 1], [0, 1])
    options = webdriver.FirefoxOptions()
    options.add_argument("--headless")
    with webdriver.Firefox(options=options) as browser:
        export_png(plot, filename=str(png), webdriver=browser)
    assert png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
print(f"KCWI source {commit}, Python version {dist.version}; PNG export passed on {arch}")
