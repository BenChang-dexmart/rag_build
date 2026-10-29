"""Deploy-1 (MILESTONES, spec rev 4): internal staff web app on this machine — phase 1a (build + automated tests).

Nothing here edits retrieve.py, package.py, any llm1.CODE file, a freeze, a fit, a prompt or a stored output.
Run with deploy/.venv/bin/python (FastAPI / uvicorn pinned in deploy/requirements-deploy.txt; the base rag/.venv is
inherited through a .pth so the worker can load torch / OpenVINO; the web process never imports them)."""
