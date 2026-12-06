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
)
SELECT
    EXTRACT(ISODOW FROM p.published_at)::INTEGER AS day_of_week,
    EXTRACT(HOUR FROM p.published_at)::INTEGER AS pub_hour,
    COUNT(p.post_id) AS posts_cnt,
    ROUND(AVG(ls.reach_count), 1) AS avg_reach,
    ROUND(AVG(
        (ls.likes_count + ls.comments_count + ls.reposts_count)::NUMERIC
        / NULLIF(ls.subscribers_count, 0) * 100
    ), 2) AS avg_er
FROM posts p
JOIN latest_snapshots ls ON ls.post_id = p.post_id
GROUP BY
    EXTRACT(ISODOW FROM p.published_at),
    EXTRACT(HOUR FROM p.published_at)
HAVING COUNT(p.post_id) >= 3
ORDER BY day_of_week, pub_hour;