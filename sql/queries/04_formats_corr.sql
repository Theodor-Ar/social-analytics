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
    p.content_format,
    p.is_ad,
    COUNT(p.post_id) AS posts_cnt,
    ROUND(AVG(p.text_length), 0) AS avg_text_len,
    ROUND(AVG(ls.reach_count), 1) AS avg_reach,
    ROUND(AVG(
        (ls.likes_count + ls.comments_count + ls.reposts_count)::NUMERIC
        / NULLIF(ls.subscribers_count, 0) * 100
    ), 2) AS avg_er,
    ROUND(CORR(
        p.text_length::DOUBLE PRECISION,
        (ls.likes_count + ls.comments_count + ls.reposts_count)::DOUBLE PRECISION
    )::NUMERIC, 3) AS len_reactions_corr
FROM posts p
JOIN latest_snapshots ls ON ls.post_id = p.post_id
GROUP BY p.content_format, p.is_ad
ORDER BY p.is_ad, avg_er DESC;