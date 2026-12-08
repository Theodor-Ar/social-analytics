CREATE TYPE content_format_enum AS ENUM ('text', 'photo', 'video', 'poll', 'mixed');
CREATE TYPE business_scale_enum AS ENUM ('small', 'medium', 'large');

CREATE TABLE platforms (
    platform_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    api_base_url VARCHAR(255) NOT NULL
);

CREATE TABLE companies (
    company_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    industry VARCHAR(150) NOT NULL,
    business_scale business_scale_enum NOT NULL
);

CREATE TABLE communities (
    community_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    platform_id INTEGER NOT NULL REFERENCES platforms(platform_id) ON DELETE RESTRICT,
    company_id INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE RESTRICT,
    external_id VARCHAR(100) NOT NULL,
    url VARCHAR(255) NOT NULL,
    created_at DATE NOT NULL,
    CONSTRAINT uq_communities_platform_ext UNIQUE (platform_id, external_id)
);

CREATE TABLE ad_campaigns (
    campaign_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE RESTRICT,
    name VARCHAR(255) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    budget NUMERIC(12, 2) NOT NULL CHECK (budget >= 0),
    leads_count INTEGER NOT NULL DEFAULT 0 CHECK (leads_count >= 0),
    revenue NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (revenue >= 0),
    CONSTRAINT chk_campaign_dates CHECK (end_date >= start_date)
);

CREATE TABLE posts (
    post_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    community_id INTEGER NOT NULL REFERENCES communities(community_id) ON DELETE RESTRICT,
    campaign_id INTEGER REFERENCES ad_campaigns(campaign_id) ON DELETE SET NULL,
    external_post_id VARCHAR(100) NOT NULL,
    published_at TIMESTAMP NOT NULL,
    post_text TEXT,
    text_length INTEGER GENERATED ALWAYS AS (COALESCE(LENGTH(post_text), 0)) STORED,
    content_format content_format_enum NOT NULL,
    is_ad BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT uq_posts_community_ext UNIQUE (community_id, external_post_id),
    CONSTRAINT chk_posts_ad_campaign CHECK (campaign_id IS NULL OR is_ad = TRUE)
);

CREATE TABLE topics (
    topic_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE post_topics (
    post_id INTEGER NOT NULL REFERENCES posts(post_id) ON DELETE CASCADE,
    topic_id INTEGER NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
    PRIMARY KEY (post_id, topic_id)
);

CREATE TABLE api_responses (
    response_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fetched_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status_code INTEGER NOT NULL CHECK (status_code BETWEEN 100 AND 599),
    raw_payload JSONB NOT NULL
);

CREATE TABLE metric_snapshots (
    snapshot_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    post_id INTEGER NOT NULL REFERENCES posts(post_id) ON DELETE CASCADE,
    response_id INTEGER NOT NULL REFERENCES api_responses(response_id) ON DELETE RESTRICT,
    measured_at TIMESTAMP NOT NULL,
    subscribers_count INTEGER NOT NULL CHECK (subscribers_count >= 0),
    views_count INTEGER NOT NULL DEFAULT 0 CHECK (views_count >= 0),
    reach_count INTEGER NOT NULL DEFAULT 0 CHECK (reach_count >= 0),
    likes_count INTEGER NOT NULL DEFAULT 0 CHECK (likes_count >= 0),
    comments_count INTEGER NOT NULL DEFAULT 0 CHECK (comments_count >= 0),
    reposts_count INTEGER NOT NULL DEFAULT 0 CHECK (reposts_count >= 0),
    CONSTRAINT uq_snapshots_post_measured UNIQUE (post_id, measured_at)
);