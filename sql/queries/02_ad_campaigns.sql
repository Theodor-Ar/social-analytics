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
campaign_posts AS (
    SELECT
        p.campaign_id,
        COUNT(p.post_id) AS posts_cnt,
        ROUND(AVG(ls.reach_count), 1) AS avg_reach,
        ROUND(AVG(
            (ls.likes_count + ls.comments_count + ls.reposts_count)::NUMERIC
            / NULLIF(ls.subscribers_count, 0) * 100
        ), 2) AS avg_er
    FROM posts p
    JOIN latest_snapshots ls ON ls.post_id = p.post_id
    WHERE p.campaign_id IS NOT NULL
    GROUP BY p.campaign_id
)
SELECT
    co.name AS company_name,
    ac.name AS campaign_name,
    ac.budget,
    ac.leads_count,
    ac.revenue,
    COALESCE(cp.posts_cnt, 0) AS posts_cnt,
    cp.avg_reach,
    cp.avg_er,
    ROUND(ac.budget / NULLIF(ac.leads_count, 0), 2) AS cpl,
    ROUND((ac.revenue - ac.budget) / NULLIF(ac.budget, 0) * 100, 2) AS romi_pct
FROM ad_campaigns ac
JOIN companies co ON co.company_id = ac.company_id
LEFT JOIN campaign_posts cp ON cp.campaign_id = ac.campaign_id
ORDER BY romi_pct DESC NULLS LAST;