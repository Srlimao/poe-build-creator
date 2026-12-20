"""SQLite + FTS5 schema definitions for PoE2 vault data."""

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
DROP TABLE IF EXISTS essences;
DROP TABLE IF EXISTS liquid_emotions;
DROP TABLE IF EXISTS augments_fts;
DROP TABLE IF EXISTS augments;
DROP TABLE IF EXISTS world_entities;
DROP TABLE IF EXISTS patch_notes_fts;
DROP TABLE IF EXISTS patch_entity_links;
DROP TABLE IF EXISTS patch_notes;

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
    gem_type TEXT,
    tier INTEGER DEFAULT 1,
    color TEXT NOT NULL,
    is_support INTEGER NOT NULL,
    tags_json TEXT NOT NULL,
    weapon_types_json TEXT NOT NULL,
    skill_types_json TEXT NOT NULL,
    require_skill_types_json TEXT NOT NULL,
    exclude_skill_types_json TEXT NOT NULL,
    obtainable INTEGER NOT NULL DEFAULT 1,
    is_lineage INTEGER NOT NULL DEFAULT 0,
    crafting_level INTEGER NOT NULL DEFAULT 0,
    obtainable_status TEXT NOT NULL DEFAULT 'craftable',
    data_json TEXT NOT NULL
);
CREATE INDEX idx_gems_support ON gems(is_support);
CREATE INDEX idx_gems_obtainable ON gems(is_support, obtainable);
CREATE VIRTUAL TABLE gems_fts USING fts5(name, gem_type, tags_json, description, content='gems', content_rowid='id');

CREATE TABLE passives (
    node_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    ascendancy TEXT,
    classes_start_json TEXT NOT NULL,
    stats_text TEXT NOT NULL,
    data_json TEXT NOT NULL
);
CREATE INDEX idx_passives_kind ON passives(kind);
CREATE VIRTUAL TABLE passives_fts USING fts5(node_id, name, kind, ascendancy, classes_start, stats_text);

CREATE TABLE passive_edges (
    src_id TEXT NOT NULL,
    dst_id TEXT NOT NULL
);
CREATE INDEX idx_passive_edges_src ON passive_edges(src_id);

CREATE TABLE anoints (
    node_id TEXT NOT NULL,
    name TEXT NOT NULL,
    emotions_json TEXT NOT NULL,
    stats_text TEXT NOT NULL
);

CREATE TABLE essences (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    tier INTEGER DEFAULT 0,
    essence_type TEXT,
    data_json TEXT NOT NULL
);

CREATE TABLE liquid_emotions (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    tier_level INTEGER DEFAULT 0,
    radius_jewel INTEGER DEFAULT 0,
    data_json TEXT NOT NULL
);

CREATE TABLE augments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name TEXT NOT NULL,
    slot TEXT NOT NULL,
    augment_type TEXT NOT NULL,
    text TEXT NOT NULL,
    data_json TEXT NOT NULL
);
CREATE VIRTUAL TABLE augments_fts USING fts5(item_name, slot, augment_type, text, content='augments', content_rowid='id');

CREATE TABLE world_entities (
    kind TEXT NOT NULL,
    id TEXT NOT NULL,
    name TEXT NOT NULL,
    data_json TEXT NOT NULL
);
CREATE INDEX idx_world_kind ON world_entities(kind, name);

CREATE TABLE patch_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id TEXT NOT NULL UNIQUE,
    patch TEXT NOT NULL,
    section TEXT NOT NULL,
    subsection TEXT NOT NULL,
    category TEXT NOT NULL,
    change_type TEXT NOT NULL,
    entity_name TEXT NOT NULL,
    renamed_to TEXT,
    summary TEXT NOT NULL,
    details_json TEXT NOT NULL,
    full_text TEXT NOT NULL,
    data_json TEXT NOT NULL
);
CREATE INDEX idx_patch_notes_cat ON patch_notes(patch, category, change_type);
CREATE INDEX idx_patch_notes_entity ON patch_notes(lower(entity_name));
CREATE VIRTUAL TABLE patch_notes_fts USING fts5(patch, section, subsection, category, entity_name, full_text, content='patch_notes', content_rowid='id');

CREATE TABLE patch_entity_links (
    patch_note_id INTEGER NOT NULL,
    entity_kind TEXT NOT NULL,
    entity_key TEXT NOT NULL
);
CREATE INDEX idx_patch_entity_links ON patch_entity_links(entity_kind, entity_key);
"""


def init_schema(conn: sqlite3.Connection) -> None:
    """Drop and recreate all PoE2 tables and FTS5 indexes."""
    conn.executescript(SCHEMA_SQL)
