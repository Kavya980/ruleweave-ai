# Backend replacement notes

- Kept the original schema, service modules, agent workflow, ML modules, monitoring connectors, notification service, migrations and existing endpoints.
- Added `app/api/v1/extended_routes.py` and registered its router in `app/main.py`.
- Added admin bootstrap CLI at `app/scripts/create_admin.py`.
- Added `BACKEND_README.md` with Windows setup, API list and explicit feature boundaries.
- Python bytecode compilation (`compileall`) passed for the backend source tree.

A successful compile is not the same as a live PostgreSQL/LLM/Docker integration test. Run those in the user's environment after Docker Desktop and provider credentials are configured.
