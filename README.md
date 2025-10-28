# Mentat

Analyse Skupper logs.


See https://deepwiki.com/mgoulish/mentat


## Installation

If you can, install `pyyaml` globally.

If you cannot, use [uv](https://docs.astral.sh/uv/) to set up env:

```
uv pip install -e .
``` 


## Quickstart


```bash
skupper debug dump
```

Move contents of tar file to `./dump`.


```bash
run mentat.py dump/
```

or, if running `uv`:

```bash
uv run mentat.py dump/
```

## Required Dump Layout

Mentat assumes the unpacked `skupper debug dump` directory includes the following files:
- `versions/configmaps/skupper-site.yaml`
- `versions/configmaps/skupper-internal.yaml`
- `<site>/pods/<skupper-router-*>/pod.yaml`
- `<site>/pods/<skupper-router-*>/logs/router-logs.txt` (optional `router-logs-previous.txt` is also used when present)
- `<site>/pods/<skupper-service-controller-*>/pod.yaml` (needed for service controller details)
