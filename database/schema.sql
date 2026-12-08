-- FitMatch AI — PostgreSQL schema
-- Mirrors backend/app/models/*.py. All measurements are in centimetres.
--
--   createdb fitmatch
--   psql -d fitmatch -f database/schema.sql
--
-- Then set FITMATCH_DATABASE_URL=postgresql+psycopg://user:pass@host:5432/fitmatch
-- and FITMATCH_AUTO_CREATE_TABLES=false.

BEGIN;

CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(120) NOT NULL,
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    age             INTEGER,
    gender          VARCHAR(16)  NOT NULL DEFAULT 'men',
    country         VARCHAR(80),
    preferred_unit  VARCHAR(8)   NOT NULL DEFAULT 'in',
    is_admin        BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT ck_users_unit CHECK (preferred_unit IN ('in', 'cm')),
    CONSTRAINT ck_users_age CHECK (age IS NULL OR (age >= 13 AND age <= 110))
);
CREATE INDEX IF NOT EXISTS ix_users_email_lower ON users (lower(email));

CREATE TABLE IF NOT EXISTS user_measurements (
    id           SERIAL PRIMARY KEY,
    user_id      INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    chest_cm     DOUBLE PRECISION,
    shoulder_cm  DOUBLE PRECISION,
    waist_cm     DOUBLE PRECISION,
    hip_cm       DOUBLE PRECISION,
    neck_cm      DOUBLE PRECISION,
    sleeve_cm    DOUBLE PRECISION,
    height_cm    DOUBLE PRECISION,
    weight_kg    DOUBLE PRECISION,
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_meas_chest    CHECK (chest_cm    IS NULL OR chest_cm    BETWEEN 50  AND 200),
    CONSTRAINT ck_meas_waist    CHECK (waist_cm    IS NULL OR waist_cm    BETWEEN 40  AND 200),
    CONSTRAINT ck_meas_hip      CHECK (hip_cm      IS NULL OR hip_cm      BETWEEN 40  AND 210),
    CONSTRAINT ck_meas_shoulder CHECK (shoulder_cm IS NULL OR shoulder_cm BETWEEN 25  AND 80),
    CONSTRAINT ck_meas_height   CHECK (height_cm   IS NULL OR height_cm   BETWEEN 100 AND 250)
);

CREATE TABLE IF NOT EXISTS measurement_history (
    id           SERIAL PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    chest_cm     DOUBLE PRECISION,
    shoulder_cm  DOUBLE PRECISION,
    waist_cm     DOUBLE PRECISION,
    hip_cm       DOUBLE PRECISION,
    neck_cm      DOUBLE PRECISION,
    sleeve_cm    DOUBLE PRECISION,
    height_cm    DOUBLE PRECISION,
    weight_kg    DOUBLE PRECISION,
    source       VARCHAR(32) NOT NULL DEFAULT 'manual',
    recorded_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_measurement_history_user_time
    ON measurement_history (user_id, recorded_at);

CREATE TABLE IF NOT EXISTS user_fit_preferences (
    id                 SERIAL PRIMARY KEY,
    user_id            INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    preferred_fit      VARCHAR(24) NOT NULL DEFAULT 'regular',
    preferred_ease_cm  DOUBLE PRECISION,
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS brands (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(80)  NOT NULL UNIQUE,
    slug        VARCHAR(80)  NOT NULL UNIQUE,
    country     VARCHAR(80),
    website     VARCHAR(255),
    notes       TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_brands_slug ON brands (slug);

CREATE TABLE IF NOT EXISTS clothing_categories (
    id                SERIAL PRIMARY KEY,
    name              VARCHAR(80) NOT NULL UNIQUE,
    slug              VARCHAR(80) NOT NULL UNIQUE,
    description       TEXT,
    measurement_note  TEXT,
    sort_order        INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_categories_slug ON clothing_categories (slug);

CREATE TABLE IF NOT EXISTS products (
    id           SERIAL PRIMARY KEY,
    brand_id     INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    category_id  INTEGER NOT NULL REFERENCES clothing_categories(id) ON DELETE CASCADE,
    name         VARCHAR(160) NOT NULL,
    fit_type     VARCHAR(24)  NOT NULL DEFAULT 'regular',
    gender       VARCHAR(16)  NOT NULL DEFAULT 'men',
    product_url  VARCHAR(500),
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT uq_product_identity UNIQUE (brand_id, category_id, name, fit_type)
);

CREATE TABLE IF NOT EXISTS brand_size_charts (
    id                  SERIAL PRIMARY KEY,
    brand_id            INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    category_id         INTEGER NOT NULL REFERENCES clothing_categories(id) ON DELETE CASCADE,
    size_label          VARCHAR(16) NOT NULL,
    size_order          INTEGER NOT NULL DEFAULT 0,
    fit_type            VARCHAR(24) NOT NULL DEFAULT 'regular',
    gender              VARCHAR(16) NOT NULL DEFAULT 'men',

    -- Finished garment measurements, centimetres.
    chest_cm            DOUBLE PRECISION,   -- full circumference
    waist_cm            DOUBLE PRECISION,   -- full circumference
    shoulder_cm         DOUBLE PRECISION,   -- flat, seam to seam
    sleeve_cm           DOUBLE PRECISION,
    garment_length_cm   DOUBLE PRECISION,

    measurement_type    VARCHAR(16) NOT NULL DEFAULT 'finished',
    data_quality        VARCHAR(24) NOT NULL DEFAULT 'illustrative_sample',
    source_url          VARCHAR(500),
    notes               TEXT,
    verified_at         DATE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_size_chart_row UNIQUE (brand_id, category_id, fit_type, size_label, gender),
    CONSTRAINT ck_chart_quality CHECK (data_quality IN ('verified', 'illustrative_sample', 'unavailable')),
    CONSTRAINT ck_chart_measure_type CHECK (measurement_type IN ('finished', 'body'))
);
CREATE INDEX IF NOT EXISTS ix_size_chart_lookup
    ON brand_size_charts (brand_id, category_id, gender);

CREATE TABLE IF NOT EXISTS recommendations (
    id                   SERIAL PRIMARY KEY,
    user_id              INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    brand_id             INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    category_id          INTEGER NOT NULL REFERENCES clothing_categories(id) ON DELETE CASCADE,
    product_id           INTEGER REFERENCES products(id) ON DELETE SET NULL,
    recommended_size     VARCHAR(16) NOT NULL,
    recommended_fit      VARCHAR(24) NOT NULL,
    compatibility_score  DOUBLE PRECISION NOT NULL,
    confidence           INTEGER NOT NULL,
    confidence_label     VARCHAR(16) NOT NULL,
    data_quality         VARCHAR(24) NOT NULL,
    explanation          TEXT NOT NULL,
    result_payload       JSONB NOT NULL DEFAULT '{}'::jsonb,
    input_payload        JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_recommendations_user_time
    ON recommendations (user_id, created_at);

CREATE TABLE IF NOT EXISTS recommendation_feedback (
    id                 SERIAL PRIMARY KEY,
    recommendation_id  INTEGER NOT NULL REFERENCES recommendations(id) ON DELETE CASCADE,
    user_id            INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    verdict            VARCHAR(24) NOT NULL,
    notes              TEXT,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_feedback_verdict CHECK (verdict IN (
        'perfect', 'slightly_tight', 'too_tight', 'slightly_loose', 'too_loose'
    ))
);
CREATE INDEX IF NOT EXISTS ix_feedback_recommendation ON recommendation_feedback (recommendation_id);

CREATE TABLE IF NOT EXISTS saved_recommendations (
    id                 SERIAL PRIMARY KEY,
    user_id            INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    recommendation_id  INTEGER NOT NULL REFERENCES recommendations(id) ON DELETE CASCADE,
    label              VARCHAR(160),
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_saved_recommendation UNIQUE (user_id, recommendation_id)
);

CREATE TABLE IF NOT EXISTS saved_brands (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    brand_id        INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    category_id     INTEGER REFERENCES clothing_categories(id) ON DELETE SET NULL,
    current_size    VARCHAR(16),
    fit_experience  VARCHAR(32),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_saved_brand_scope UNIQUE (user_id, brand_id, category_id)
);

COMMIT;
