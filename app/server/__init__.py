"""Praxora's server: FastAPI on `127.0.0.1`, one module per concern (specification/ARCHITECTURE.md).

`app.py` builds the application; `auth.py` checks the `Host`, the `Origin` and the launch token; `access.py`
loads the access table and holds the one write function; `errors.py` gives the error body; `settings.py`
serves the settings.
"""
