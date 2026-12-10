# SPDX-License-Identifier: Apache-2.0
"""Checksummed, path-safe SQLite research archive export and restore."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import stat
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_ARCHIVE_BYTES=500_000_000
MAX_DATABASE_BYTES=1_000_000_000
SUPPORTED_SCHEMA_MIGRATION=2


def _sha(data: bytes) -> str: return hashlib.sha256(data).hexdigest()


def export_knowledge(database: str|Path, archive_path: str|Path) -> dict[str,Any]:
    source=Path(database).resolve(); target=Path(archive_path).resolve()
    if not source.is_file(): raise FileNotFoundError(source)
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        snapshot=Path(tmp)/"research.sqlite"
        with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(snapshot)) as dst: src.backup(dst)
        with closing(sqlite3.connect(snapshot)) as conn:
            integrity=conn.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity!="ok": raise ValueError(f"database integrity check failed: {integrity}")
            tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"projects","topics"}.issubset(tables): raise ValueError("unsupported research database schema")
            version=conn.execute("SELECT coalesce(max(version),0) FROM schema_migrations").fetchone()[0] if "schema_migrations" in tables else 0
        data=snapshot.read_bytes()
        manifest={"format":"racoon-geo-research-archive","format_version":1,"created_at":datetime.now(timezone.utc).isoformat(),"database_sha256":_sha(data),"database_bytes":len(data),"schema_migration":version}
        with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("manifest.json",json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
            z.write(snapshot,"research.sqlite")
    return {"archive":str(target),"manifest":manifest}


def inspect_archive(archive_path: str|Path) -> tuple[dict[str,Any],bytes]:
    path=Path(archive_path)
    if path.stat().st_size>MAX_ARCHIVE_BYTES: raise ValueError("archive exceeds the configured size limit")
    with zipfile.ZipFile(path) as z:
        names=[]
        for info in z.infolist():
            member=Path(info.filename)
            if member.is_absolute() or ".." in member.parts or "\\" in info.filename: raise ValueError(f"unsafe archive path: {info.filename}")
            if stat.S_ISLNK(info.external_attr >> 16): raise ValueError(f"symbolic links are not allowed in archives: {info.filename}")
            if info.file_size>MAX_DATABASE_BYTES: raise ValueError("archive member exceeds size limit")
            names.append(info.filename)
        if sorted(names)!=["manifest.json","research.sqlite"]: raise ValueError("archive must contain exactly manifest.json and research.sqlite")
        manifest=json.loads(z.read("manifest.json")); data=z.read("research.sqlite")
    if manifest.get("format")!="racoon-geo-research-archive" or manifest.get("format_version")!=1: raise ValueError("unsupported archive manifest")
    if manifest.get("database_bytes")!=len(data) or manifest.get("database_sha256")!=_sha(data): raise ValueError("database checksum or size does not match manifest")
    if int(manifest.get("schema_migration",0))>SUPPORTED_SCHEMA_MIGRATION: raise ValueError("archive schema is newer than this runtime")
    with tempfile.NamedTemporaryFile(suffix=".sqlite") as tmp:
        tmp.write(data);tmp.flush()
        with closing(sqlite3.connect(tmp.name)) as conn:
            if conn.execute("PRAGMA integrity_check").fetchone()[0]!="ok": raise ValueError("archived SQLite database failed integrity_check")
            tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"projects","topics"}.issubset(tables): raise ValueError("archive database is missing required tables")
    return manifest,data


def restore_archive(archive_path: str|Path, destination: str|Path, overwrite: bool=False) -> dict[str,Any]:
    manifest,data=inspect_archive(archive_path)
    dest=Path(destination).resolve();dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists() and not overwrite: raise FileExistsError(f"destination already exists: {dest}")
    fd,tmp_name=tempfile.mkstemp(prefix=".restore-",dir=dest.parent)
    try:
        with os.fdopen(fd,"wb") as handle: handle.write(data)
        schema=Path(__file__).resolve().parents[1]/"schemas/geo_topic_agent.schema.sql"
        from .execution_state import migrate_execution_schema
        with closing(sqlite3.connect(tmp_name)) as conn:
            conn.execute("PRAGMA foreign_keys=ON")
            conn.executescript(schema.read_text(encoding="utf-8"))
            migrate_execution_schema(conn)
            integrity=conn.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity!="ok": raise ValueError(f"restored database failed integrity_check: {integrity}")
            conn.commit()
        if dest.exists():
            backup=dest.with_name(dest.name+".pre-restore.bak")
            if backup.exists(): raise FileExistsError(f"restore backup already exists: {backup}")
            with closing(sqlite3.connect(dest)) as src,closing(sqlite3.connect(backup)) as out: src.backup(out)
        os.replace(tmp_name,dest)
    except Exception:
        try: os.unlink(tmp_name)
        except FileNotFoundError: pass
        raise
    return {"destination":str(dest),"sha256":manifest["database_sha256"],"schema_migration":manifest.get("schema_migration",0),"integrity":"ok"}

