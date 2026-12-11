# Database Schema

17 relational PostgreSQL tables managed via Alembic (`migrations/versions/0001_initial_schema.py`), including append-only immutable `policy_versions` linked via `previous_version_id` and SHA-256 `content_hash`.
