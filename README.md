# Dockerized KCWI Data Reduction Pipeline

A cross-platform Docker container for the [Keck Cosmic Web Imager Data Reduction Pipeline (KCWI DRP)](https://kcwi-drp.readthedocs.io/). Run the pipeline on macOS (Apple Silicon) or Linux without managing local dependencies.

This checkout builds upstream KCWI DRP tag v1.3.2.

## Quick Start

### Pull the image

```bash
docker pull ghcr.io/emilyliepold/kcwidrp-docker:latest
```

### Run a reduction

```bash
docker run --rm -it -p 5006:5006 \
  -v /path/to/your/data:/data \
  ghcr.io/emilyliepold/kcwidrp-docker:latest \
  reduce_kcwi -c kcwi.cfg -b -f kb*.fits -g
```

### View live plots

Open **http://localhost:5006/?bokeh-session-id=kcwi** in your browser to see interactive Bokeh plots during reduction.

## Usage Examples

### Interactive shell

```bash
docker run --rm -it -p 5006:5006 \
  -v /path/to/your/data:/data \
  ghcr.io/emilyliepold/kcwidrp-docker:latest \
  /bin/bash
```

### Run with custom config

```bash
docker run --rm -it -p 5006:5006 \
  -v /path/to/your/data:/data \
  ghcr.io/emilyliepold/kcwidrp-docker:latest \
  reduce_kcwi -c kcwi.cfg -b -f kb*.fits -g
```

### Persist calibration data

Mount `~/.kcwidrp` to cache calibration files between runs:

```bash
docker run --rm -it -p 5006:5006 \
  -v /path/to/your/data:/data \
  -v ~/.kcwidrp:/root/.kcwidrp \
  ghcr.io/emilyliepold/kcwidrp-docker:latest \
  reduce_kcwi -b -f kb*.fits -g
```

## Shell Alias (Recommended)

Add this to your `~/.zshrc` or `~/.bashrc`:

```bash
alias kcwi='docker run --rm -it -p 5006:5006 -v "$(pwd)":/data ghcr.io/emilyliepold/kcwidrp-docker:latest'
```

Then simply run:

```bash
cd /path/to/your/data
kcwi reduce_kcwi -c kcwi.cfg -b -f kb*.fits -g
```

## Releases

The stable `:latest` image follows published releases. The version tag (for
example, `:1.3.1`) selects a specific pipeline version. For a byte-for-byte
pin, use the `@sha256:…` image reference in the
[GitHub release notes](https://github.com/EmilyLiepold/kcwidrp-docker/releases).
The `:main` tag is for branch builds and may lag automated releases.
The old minor-version alias is not updated by the release workflow.

The [upstream sync workflow](.github/workflows/sync-upstream.yml) checks Keck's
latest stable GitHub release daily. It installs KCWI DRP from the exact commit
behind the tag (not from PyPI), builds and smoke-tests AMD64 and ARM64, then
updates the wrapper pin and publishes the GitHub release and GHCR tags. The
image version follows the GitHub tag even if Python package metadata lags it. A manual run defaults to
check-only. These smoke tests do not run a science reduction.

### Rolling upstream build (`:edge`)

```bash
docker pull ghcr.io/emilyliepold/kcwidrp-docker:edge
```

The [edge workflow](.github/workflows/build-edge.yml) checks the tip of Keck's
default branch daily, without waiting for a release. It pins the source to the
exact commit and only advances `:edge` after CLI and PNG-export checks pass on
AMD64 and ARM64. If the build or checks fail, the last tested edge image remains
available. The workflow never changes `:latest` or the stable version tags.

Edge can contain unreleased changes. For a repeatable reduction, use the
`docker pull ...@sha256:...` command in the successful workflow run's summary
rather than the rolling tag. The summary also links to the upstream source
commit. Neither build runs a full science reduction.

## Building Locally

```bash
git clone https://github.com/EmilyLiepold/kcwidrp-docker.git
cd kcwidrp-docker
docker build -t kcwidrp-docker .
```

For multi-architecture builds (ARM64 + AMD64):

```bash
docker buildx build --platform linux/amd64,linux/arm64 -t kcwi-drp .
```

## Features

- **Cross-platform**: Supports both Apple Silicon (ARM64) and Intel/AMD (AMD64)
- **Live plotting**: View Bokeh plots in your browser at `localhost:5006`
- **Headless operation**: Xvfb provides a virtual display for Firefox/Selenium
- **Transparent wrapper**: Pass any command directly to the container

## Technical Details

- **Base image**: `condaforge/miniforge3:latest`
- **Python**: 3.12 (as recommended by KCWI DRP docs)
- **Browser**: Firefox (from Mozilla PPA) + geckodriver
- **Display**: Xvfb virtual framebuffer on `:99`

## Patches Applied

This container includes monkeypatches for known issues in KCWI DRP:

1. **Bokeh session ID**: Forces a fixed session ID (`kcwi`) so plots are accessible at a predictable URL
2. **`get_master_name` fix**: Patches `kcwidrp.primitives.get_master_name()` to handle edge cases where `tab['filename'][loc]` fails

## Troubleshooting

### Plots not visible in browser

Make sure you're visiting `http://localhost:5006/?bokeh-session-id=kcwi` (note the session ID parameter).

### Port 5006 already in use

Either stop the other service using port 5006, or map to a different port:

```bash
docker run --rm -it -p 5007:5006 -v "$(pwd)":/data kcwi-drp ...
# Then visit http://localhost:5007/?bokeh-session-id=kcwi
```

### Token expired error on browser reload

This shouldn't happen with the current configuration (24-hour token expiration), but if it does, simply restart the container.

## License

This Docker configuration is provided as-is. The KCWI DRP itself is developed by the KCWI Team at Keck Observatory.

## Links

- [KCWI DRP Documentation](https://kcwi-drp.readthedocs.io/)
- [KCWI DRP GitHub](https://github.com/Keck-DataReductionPipelines/KCWI_DRP)
