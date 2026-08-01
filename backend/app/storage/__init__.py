"""Storage layer: SQLite engine, ORM tables, and the repository abstraction.

SQLite (WAL) is the system of record. The live canonical :class:`ProjectSpec` is stored
as a validated JSON snapshot on the project row; versions are immutable snapshots. The
repository layer returns domain models (Pydantic), never ORM rows, across module lines.
"""
