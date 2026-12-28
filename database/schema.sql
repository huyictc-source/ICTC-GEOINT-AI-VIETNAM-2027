-- ============================================================================
-- ICTC GEOINT AI VIETNAM PROFESSIONAL 2027
-- Production Database Schema: PostgreSQL 16 + PostGIS + pgvector
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Danh mục Vietnam Geo Brain (63 tỉnh/thành & tham chiếu sáp nhập 2025–2027)
CREATE TABLE IF NOT EXISTS vn_provinces (
    province_code       VARCHAR(16) PRIMARY KEY,
    name_vi             VARCHAR(128) NOT NULL,
    name_ascii          VARCHAR(128) NOT NULL,
    region_vi           VARCHAR(128) NOT NULL,
    center_geom         GEOMETRY(Point, 4326) NOT NULL,
    boundary_geom       GEOMETRY(MultiPolygon, 4326),
    plate_codes         TEXT[] NOT NULL DEFAULT '{}',
    phone_area_codes    TEXT[] NOT NULL DEFAULT '{}',
    postal_prefixes     TEXT[] NOT NULL DEFAULT '{}',
    terrain_tags        TEXT[] NOT NULL DEFAULT '{}',
    biome_tags          TEXT[] NOT NULL DEFAULT '{}',
    highways            TEXT[] NOT NULL DEFAULT '{}',
    elevation_min_m     INTEGER DEFAULT 0,
    elevation_max_m     INTEGER DEFAULT 0,
    admin_reform_note   TEXT,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_vn_provinces_geom ON vn_provinces USING GIST (center_geom);
CREATE INDEX IF NOT EXISTS idx_vn_provinces_plates ON vn_provinces USING GIN (plate_codes);
CREATE INDEX IF NOT EXISTS idx_vn_provinces_phones ON vn_provinces USING GIN (phone_area_codes);

-- 2. Hồ sơ Điều tra GEOINT (Privacy-by-Design: không lưu binary ảnh gốc)
CREATE TABLE IF NOT EXISTS investigation_cases (
    case_id             VARCHAR(64) PRIMARY KEY,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    filename            VARCHAR(255) NOT NULL,
    sha256              CHAR(64) NOT NULL,
    dhash               VARCHAR(32) NOT NULL,
    verdict             VARCHAR(48) NOT NULL,
    verdict_label_vi    TEXT NOT NULL,
    overall_confidence  DOUBLE PRECISION NOT NULL CHECK (overall_confidence >= 0 AND overall_confidence <= 1),
    primary_province    VARCHAR(16) REFERENCES vn_provinces(province_code),
    estimated_geom      GEOMETRY(Point, 4326),
    privacy_mode        BOOLEAN NOT NULL DEFAULT TRUE,
    live_osint_used     BOOLEAN NOT NULL DEFAULT FALSE,
    total_execution_ms  DOUBLE PRECISION NOT NULL DEFAULT 0,
    markdown_report     TEXT NOT NULL,
    report_json         JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_cases_sha256 ON investigation_cases (sha256);
CREATE INDEX IF NOT EXISTS idx_cases_created_at ON investigation_cases (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_cases_geom ON investigation_cases USING GIST (estimated_geom);

-- 3. Nhật ký thực thi từng tác tử (20 AI Agents Audit Trail)
CREATE TABLE IF NOT EXISTS agent_executions (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id             VARCHAR(64) NOT NULL REFERENCES investigation_cases(case_id) ON DELETE CASCADE,
    agent_id            VARCHAR(8) NOT NULL,
    agent_code          VARCHAR(64) NOT NULL,
    capability_mode     VARCHAR(24) NOT NULL,
    status              VARCHAR(24) NOT NULL,
    execution_ms        DOUBLE PRECISION NOT NULL,
    summary_vi          TEXT NOT NULL,
    findings_json       JSONB NOT NULL DEFAULT '{}'::jsonb,
    warnings            TEXT[] NOT NULL DEFAULT '{}',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_agent_exec_case ON agent_executions (case_id, agent_id);

-- 4. Đồ thị Bằng chứng (Evidence Graph)
CREATE TABLE IF NOT EXISTS evidence_items (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id             VARCHAR(64) NOT NULL REFERENCES investigation_cases(case_id) ON DELETE CASCADE,
    evidence_code       VARCHAR(64) NOT NULL,
    agent_id            VARCHAR(8) NOT NULL,
    category            VARCHAR(64) NOT NULL,
    summary_vi          TEXT NOT NULL,
    province_code       VARCHAR(16) REFERENCES vn_provinces(province_code),
    geom                GEOMETRY(Point, 4326),
    confidence          DOUBLE PRECISION NOT NULL,
    weight              DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    is_contradiction    BOOLEAN NOT NULL DEFAULT FALSE,
    raw_value           JSONB
);

CREATE INDEX IF NOT EXISTS idx_evidence_case ON evidence_items (case_id);
CREATE INDEX IF NOT EXISTS idx_evidence_geom ON evidence_items USING GIST (geom);

-- 5. Kho Vector Đặc trưng Hình ảnh cho GeoCLIP / StreetCLIP (pgvector 512-dim)
CREATE TABLE IF NOT EXISTS visual_reference_embeddings (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    province_code       VARCHAR(16) REFERENCES vn_provinces(province_code),
    geom                GEOMETRY(Point, 4326) NOT NULL,
    source_dataset      VARCHAR(64) NOT NULL, -- VD: 'mapillary_vn', 'kartaview_vn', 'osm_poi'
    model_name          VARCHAR(64) NOT NULL, -- VD: 'geoclip-vit-l14', 'streetclip'
    embedding           VECTOR(512) NOT NULL,
    metadata_json       JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_visual_emb_hnsw
    ON visual_reference_embeddings USING hnsw (embedding vector_cosine_ops);
