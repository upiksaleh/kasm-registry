# uv for Python

[uv](https://docs.astral.sh/uv/) installs Python versions, packages and tools for the desktop user, without sudo.

## Use it

Choose **Languages** in the launch form, then **Yes** for **Install uv for Python**. A notification says when it is ready.

```sh
uv init my-app && cd my-app
uv add requests
uv run main.py
uv tool install httpie
```

- **Projects** get their own environment in `.venv`. `uv sync` builds it again from `uv.lock`.
- **Scripts with a requirement** run without a project: `uv run --with requests script.py`.
- **Another Python** is one command, such as `uv python install 3.13`, or `uv init --python 3.13` for a project.
- **Old projects** with a `requirements.txt` work with `uv venv` and `uv pip install -r requirements.txt`. The desktop has no `pip` of its own.

Tools go to `~/.local/bin`, which is in the `PATH` of the desktop, and Python versions to `~/.local/share/uv`. A persistent profile keeps both.
uv itself is installed again each time.

The server downloads uv and its Python versions from `github.com`, and packages from `pypi.org` and `files.pythonhosted.org`.
