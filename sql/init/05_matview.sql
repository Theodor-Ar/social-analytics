CREATE MATERIALIZED VIEW mv_latest_post_metrics AS
SELECT DISTINCT ON (post_id)
    post_id,
    measured_at,
    subscribers_count,
    views_count,
    reach_count,
    likes_count,
    comments_count,
    reposts_count
FROM metric_snapshots
ORDER BY post_id, measured_at DESC;

CREATE UNIQUE INDEX idx_mv_latest_post_id
    ON mv_latest_post_metrics (post_id);

CREATE OR REPLACE FUNCTION refresh_latest_post_metrics()
RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_latest_post_metrics;
END;
$$;

REVOKE ALL ON FUNCTION refresh_latest_post_metrics() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION refresh_latest_post_metrics() TO etl_loader;
GRANT SELECT ON mv_latest_post_metrics TO bi_reader, etl_loader;