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
    t.name AS topic_name,
    COUNT(p.post_id) AS posts_cnt,
    ROUND(AVG(ls.reach_count), 1) AS avg_reach,
    ROUND(AVG(ls.likes_count + ls.comments_count + ls.reposts_count), 1) AS avg_reactions,
    ROUND(AVG(
        (ls.likes_count + ls.comments_count + ls.reposts_count)::NUMERIC
        / NULLIF(ls.subscribers_count, 0) * 100
    ), 2) AS avg_er
FROM topics t
JOIN post_topics pt ON pt.topic_id = t.topic_id
JOIN posts p ON p.post_id = pt.post_id
JOIN latest_snapshots ls ON ls.post_id = p.post_id
GROUP BY t.topic_id, t.name
HAVING COUNT(p.post_id) >= 5
ORDER BY avg_er DESC;