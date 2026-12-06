from __future__ import annotations

from sqlalchemy import create_engine, text

from config import settings


def run_verification() -> None:
    """Контрольная сверка после загрузки (раздел 2.3): COUNT(*), суммы и граничные даты."""
    engine = create_engine(settings.DB_URL)

    tables = [
        "platforms",
        "companies",
        "communities",
        "ad_campaigns",
        "posts",
        "topics",
        "post_topics",
        "api_responses",
        "metric_snapshots",
        "mv_latest_post_metrics",
    ]

    with engine.connect() as conn:
        print("\n=== Контрольная сверка: количество строк ===")
        for tbl in tables:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar_one()
            print(f"  {tbl:<25} {cnt:>8,}")

        print("\n=== Контрольная сверка: агрегаты и границы дат ===")
        sums = conn.execute(
            text(
                """
                SELECT
                    SUM(views_count) AS total_views,
                    SUM(likes_count) AS total_likes,
                    (SELECT SUM(budget) FROM ad_campaigns) AS total_budget,
                    (SELECT MIN(published_at) FROM posts) AS min_pub,
                    (SELECT MAX(published_at) FROM posts) AS max_pub
                FROM metric_snapshots;
                """
            )
        ).mappings().one()

        print(f"  Сумма views_count:        {sums['total_views']:,}")
        print(f"  Сумма likes_count:        {sums['total_likes']:,}")
        print(f"  Суммарный budget:         {sums['total_budget']:,.2f} руб.")
        print(f"  Период публикаций:        {sums['min_pub']} .. {sums['max_pub']}")

        print("\n=== Превью по форматам (сверка с Таблицей 2 курсовой) ===")
        fmt_rows = conn.execute(
            text(
                """
                SELECT
                    p.content_format,
                    p.is_ad,
                    COUNT(p.post_id) AS posts_cnt,
                    ROUND(AVG(p.text_length), 0) AS avg_len,
                    ROUND(AVG(ls.reach_count), 1) AS avg_reach,
                    ROUND(AVG(
                        (ls.likes_count + ls.comments_count + ls.reposts_count)::NUMERIC
                        / NULLIF(ls.subscribers_count, 0) * 100
                    ), 2) AS avg_er,
                    ROUND(CORR(
                        p.text_length::DOUBLE PRECISION,
                        (ls.likes_count + ls.comments_count + ls.reposts_count)::DOUBLE PRECISION
                    )::NUMERIC, 3) AS len_corr
                FROM posts p
                JOIN mv_latest_post_metrics ls ON ls.post_id = p.post_id
                GROUP BY p.content_format, p.is_ad
                ORDER BY p.is_ad, avg_er DESC;
                """
            )
        ).mappings().all()

        print(f"  {'Формат':<8} {'Реклама':<8} {'Постов':>6} {'Длина':>7} {'Охват':>9} {'ER, %':>7} {'CORR':>8}")
        for r in fmt_rows:
            print(
                f"  {r['content_format']:<8} {str(r['is_ad']):<8} {r['posts_cnt']:>6} "
                f"{int(r['avg_len']):>7} {float(r['avg_reach']):>9.1f} "
                f"{float(r['avg_er']):>7.2f} {float(r['len_corr']):>8.3f}"
            )

    engine.dispose()