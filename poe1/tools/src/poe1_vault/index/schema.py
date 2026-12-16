"""SQLite + FTS5 schema definitions for PoE1 vault data."""

from __future__ import annotations

import sqlite3

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;

DROP TABLE IF EXISTS uniques_fts;
DROP TABLE IF EXISTS uniques;
DROP TABLE IF EXISTS bases_fts;
DROP TABLE IF EXISTS bases;
DROP TABLE IF EXISTS mod_weights;
DROP TABLE IF EXISTS mods_fts;
DROP TABLE IF EXISTS mods;
DROP TABLE IF EXISTS gems_fts;
DROP TABLE IF EXISTS gems;
DROP TABLE IF EXISTS passive_edges;
DROP TABLE IF EXISTS passives_fts;
DROP TABLE IF EXISTS passives;
DROP TABLE IF EXISTS anoints;
DROP TABLE IF EXISTS cluster_notables;
DROP TABLE IF EXISTS crafting_bench;
DROP TABLE IF EXISTS essences;
DROP TABLE IF EXISTS fossils;
DROP TABLE IF EXISTS world_entities;

CREATE TABLE uniques (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    base_type TEXT NOT NULL,
    slot TEXT NOT NULL,
    league TEXT,
    requires_level INTEGER DEFAULT 0,
    tags_json TEXT NOT NULL,
    data_json TEXT NOT NULL
);
CREATE VIRTUAL TABLE uniques_fts USING fts5(name, base_type, slot, raw_text, content='uniques', content_rowid='id');

CREATE TABLE bases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    base_id TEXT,
    slot TEXT NOT NULL,
    item_type TEXT,
    item_class TEXT,
    drop_level INTEGER DEFAULT 1,
    tags_json TEXT NOT NULL,
    influence_tags_json TEXT NOT NULL,
    data_json TEXT NOT NULL
);
CREATE VIRTUAL TABLE bases_fts USING fts5(name, slot, item_type, item_class, tags_json, content='bases', content_rowid='id');

CREATE TABLE mods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mod_id TEXT NOT NULL,
    pool TEXT NOT NULL,
    generation_type TEXT NOT NULL,
    affix TEXT,
    text TEXT NOT NULL,
    required_level INTEGER DEFAULT 1,
    mod_group TEXT,
    groups_json TEXT NOT NULL,
    mod_tags_json TEXT NOT NULL,
    allowed_types_json TEXT NOT NULL,
    weights_json TEXT NOT NULL,
    data_json TEXT NOT NULL
);
CREATE INDEX idx_mods_pool_gen ON mods(pool, generation_type);
CREATE INDEX idx_mods_level ON mods(required_level);
CREATE VIRTUAL TABLE mods_fts USING fts5(mod_id, affix, text, mod_group, mod_tags_json, content='mods', content_rowid='id');

CREATE TABLE mod_weights (
    mod_row_id INTEGER NOT NULL,
    ord INTEGER NOT NULL,
    tag TEXT NOT NULL,
    weight INTEGER NOT NULL
);
CREATE INDEX idx_mod_weights_tag ON mod_weights(tag, weight);

CREATE TABLE gems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id TEXT NOT NULL,
    name TEXT NOT NULL,
    granted_effect_id TEXT,
    color TEXT NOT NULL,
    is_support INTEGER NOT NULL,
    is_transfigured INTEGER NOT NULL,
    is_vaal INTEGER NOT NULL,
    is_awakened INTEGER NOT NULL,
    tags_json TEXT NOT NULL,
    skill_types_json TEXT NOT NULL,
    require_skill_types_json TEXT NOT NULL,
    exclude_skill_types_json TEXT NOT NULL,
    data_json TEXT NOT NULL
);
CREATE INDEX idx_gems_support ON gems(is_support);
CREATE VIRTUAL TABLE gems_fts USING fts5(name, tags_json, description, content='gems', content_rowid='id');

CREATE TABLE passives (
    node_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    ascendancy TEXT,
    stats_text TEXT NOT NULL,
    data_json TEXT NOT NULL
);
CREATE INDEX idx_passives_kind ON passives(kind);
CREATE VIRTUAL TABLE passives_fts USING fts5(node_id, name, kind, ascendancy, stats_text);

CREATE TABLE passive_edges (
    src_id TEXT NOT NULL,
    dst_id TEXT NOT NULL
);
CREATE INDEX idx_passive_edges_src ON passive_edges(src_id);

CREATE TABLE anoints (
    node_id TEXT NOT NULL,
    name TEXT NOT NULL,
    oils_json TEXT NOT NULL,
    stats_text TEXT NOT NULL
);

CREATE TABLE cluster_notables (
    id TEXT NOT NULL,
    name TEXT NOT NULL,
    data_json TEXT NOT NULL
);

CREATE TABLE crafting_bench (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    craft_type TEXT,
    data_json TEXT NOT NULL
);

CREATE TABLE essences (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    tier INTEGER DEFAULT 0,
    data_json TEXT NOT NULL
);

CREATE TABLE fossils (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    data_json TEXT NOT NULL
);

CREATE TABLE world_entities (
    kind TEXT NOT NULL,
    id TEXT NOT NULL,
    name TEXT NOT NULL,
    data_json TEXT NOT NULL
);
CREATE INDEX idx_world_kind ON world_entities(kind, name);
"""


def init_schema(conn: sqlite3.Connection) -> None:
    """Drop and recreate all tables and FTS5 indexes."""
    conn.executescript(SCHEMA_SQL)
