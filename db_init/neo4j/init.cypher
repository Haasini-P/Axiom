// ============================================================
// AXIOM Knowledge Graph Schema — Neo4j Init Script
// ISO 14224 / CFIHOS Compliant
// ============================================================

// --- Constraints (uniqueness & existence) ---

// Equipment tags must be unique (CFIHOS compliant tagging)
CREATE CONSTRAINT equipment_tag_unique IF NOT EXISTS
FOR (e:Equipment) REQUIRE e.tag IS UNIQUE;

// Document IDs must be unique
CREATE CONSTRAINT document_id_unique IF NOT EXISTS
FOR (d:Document) REQUIRE d.doc_id IS UNIQUE;

// Event IDs must be unique
CREATE CONSTRAINT event_id_unique IF NOT EXISTS
FOR (ev:Event) REQUIRE ev.event_id IS UNIQUE;

// Person IDs must be unique
CREATE CONSTRAINT person_id_unique IF NOT EXISTS
FOR (p:Person) REQUIRE p.person_id IS UNIQUE;

// Regulation standard IDs must be unique
CREATE CONSTRAINT regulation_id_unique IF NOT EXISTS
FOR (r:Regulation) REQUIRE r.standard_id IS UNIQUE;

// Process parameter names scoped to equipment
CREATE CONSTRAINT param_name_unique IF NOT EXISTS
FOR (pp:ProcessParameter) REQUIRE pp.param_id IS UNIQUE;

// Failure mode IDs must be unique
CREATE CONSTRAINT failuremode_id_unique IF NOT EXISTS
FOR (fm:FailureMode) REQUIRE fm.fm_id IS UNIQUE;

// --- Indexes for fast lookups ---

// Document hash index (deduplication)
CREATE INDEX doc_hash_index IF NOT EXISTS FOR (d:Document) ON (d.hash);

// Document type index (classification routing)
CREATE INDEX doc_type_index IF NOT EXISTS FOR (d:Document) ON (d.doc_type);

// Event timestamp index (timeline queries)
CREATE INDEX event_timestamp_index IF NOT EXISTS FOR (ev:Event) ON (ev.timestamp);

// Event type index
CREATE INDEX event_type_index IF NOT EXISTS FOR (ev:Event) ON (ev.event_type);

// Equipment class index (ISO 14224 taxonomy)
CREATE INDEX equipment_class_index IF NOT EXISTS FOR (e:Equipment) ON (e.equipment_class);

// Equipment location index
CREATE INDEX equipment_location_index IF NOT EXISTS FOR (e:Equipment) ON (e.location);

// Equipment operating state index
CREATE INDEX equipment_state_index IF NOT EXISTS FOR (e:Equipment) ON (e.operating_state);

// FailureMode category index (ISO 14224 mapped)
CREATE INDEX fm_category_index IF NOT EXISTS FOR (fm:FailureMode) ON (fm.category);

// Person role index
CREATE INDEX person_role_index IF NOT EXISTS FOR (p:Person) ON (p.role);

// Regulation jurisdiction index
CREATE INDEX regulation_jurisdiction_index IF NOT EXISTS FOR (r:Regulation) ON (r.jurisdiction);

// --- Full-text search indexes ---
CREATE FULLTEXT INDEX equipment_fulltext IF NOT EXISTS
FOR (e:Equipment) ON EACH [e.tag, e.name, e.description];

CREATE FULLTEXT INDEX document_fulltext IF NOT EXISTS
FOR (d:Document) ON EACH [d.title, d.content_summary];

CREATE FULLTEXT INDEX event_fulltext IF NOT EXISTS
FOR (ev:Event) ON EACH [ev.description, ev.root_cause];
