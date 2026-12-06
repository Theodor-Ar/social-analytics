CREATE INDEX idx_snapshots_latest_cov
    ON metric_snapshots (post_id, measured_at DESC)
    INCLUDE (subscribers_count, reach_count, likes_count, comments_count, reposts_count);

CREATE INDEX idx_posts_community_published
    ON posts (community_id, published_at);

DROP INDEX IF EXISTS idx_posts_community_id;