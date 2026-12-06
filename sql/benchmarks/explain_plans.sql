\echo '=== План 1: Покрывающий индекс idx_snapshots_latest_cov (Index Only Scan) ==='
EXPLAIN (ANALYZE, BUFFERS)
WITH latest_snapshots AS (
    SELECT DISTINCT ON (post_id)
        post_id,
        subscribers_count,
        reach_count,
        likes_count,
        comments_count,
        reposts_count
    FROM metric_snapshots
    ORDER BY post_id, measured_at DESC
),
monthly_stats AS (
    SELECT
        co.company_id,
        co.name AS company_name,
        DATE_TRUNC('month', p.published_at)::DATE AS pub_month,
        COUNT(p.post_id) AS posts_cnt,
        ROUND(AVG(ls.reach_count), 1) AS avg_reach,
        ROUND(AVG(
            (ls.likes_count + ls.comments_count + ls.reposts_count)::NUMERIC
            / NULLIF(ls.subscribers_count, 0) * 100
        ), 2) AS avg_er
    FROM posts p
    JOIN communities cm ON cm.community_id = p.community_id
    JOIN companies co ON co.company_id = cm.company_id
    JOIN latest_snapshots ls ON ls.post_id = p.post_id
    GROUP BY co.company_id, co.name, DATE_TRUNC('month', p.published_at)
)
SELECT
    company_name,
    pub_month,
    posts_cnt,
    avg_reach,
    avg_er,
    ROUND(avg_er - LAG(avg_er) OVER (
        PARTITION BY company_id ORDER BY pub_month
    ), 2) AS er_mom_diff
FROM monthly_stats
ORDER BY company_name, pub_month;

\echo '=== План 2: Материализованное представление mv_latest_post_metrics ==='
EXPLAIN (ANALYZE, BUFFERS)
WITH monthly_stats AS (
    SELECT
        co.company_id,
        co.name AS company_name,
        DATE_TRUNC('month', p.published_at)::DATE AS pub_month,
        COUNT(p.post_id) AS posts_cnt,
        ROUND(AVG(ls.reach_count), 1) AS avg_reach,
        ROUND(AVG(
            (ls.likes_count + ls.comments_count + ls.reposts_count)::NUMERIC
            / NULLIF(ls.subscribers_count, 0) * 100
        ), 2) AS avg_er
    FROM posts p
    JOIN communities cm ON cm.community_id = p.community_id
    JOIN companies co ON co.company_id = cm.company_id
    JOIN mv_latest_post_metrics ls ON ls.post_id = p.post_id
    GROUP BY co.company_id, co.name, DATE_TRUNC('month', p.published_at)
)
SELECT
    company_name,
    pub_month,
    posts_cnt,
    avg_reach,
    avg_er,
    ROUND(avg_er - LAG(avg_er) OVER (
        PARTITION BY company_id ORDER BY pub_month
    ), 2) AS er_mom_diff
FROM monthly_stats
ORDER BY company_name, pub_month;