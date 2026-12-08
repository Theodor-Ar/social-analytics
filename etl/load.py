from __future__ import annotations

from typing import Any

import pandas as pd

from sqlalchemy import MetaData, Table, create_engine, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Connection

from config import settings


BATCH_SIZE = settings.BATCH_SIZE


def _clean_value(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, pd.Timestamp):
        return val.to_pydatetime()
    if pd.isna(val):
        return None
    if hasattr(val, "item"):
        return val.item()
    return val


def _clean_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: _clean_value(v) for k, v in row.items()} for row in records]


def _batch_insert_ignore(
    conn: Connection,
    table: Table,
    records: list[dict[str, Any]],
    chunksize: int = BATCH_SIZE,
) -> None:
    cleaned = _clean_records(records)
    for start in range(0, len(cleaned), chunksize):
        batch = cleaned[start : start + chunksize]
        stmt = pg_insert(table).values(batch).on_conflict_do_nothing()
        conn.execute(stmt)


def load_to_postgres(
    dataset: dict[str, Any],
    posts_df: pd.DataFrame,
    snapshots_df: pd.DataFrame,
) -> None:
    """Последовательная транзакционная батч-загрузка от родительских таблиц к дочерним."""
    engine = create_engine(settings.DB_URL)

    with engine.begin() as conn:
        metadata = MetaData()
        tables = {
            name: Table(name, metadata, autoload_with=conn)
            for name in (
                "platforms",
                "companies",
                "communities",
                "ad_campaigns",
                "posts",
                "topics",
                "post_topics",
                "api_responses",
                "metric_snapshots",
            )
        }

        _batch_insert_ignore(conn, tables["platforms"], dataset["platforms"])
        platform_map = dict(
            conn.execute(select(tables["platforms"].c.name, tables["platforms"].c.platform_id)).all()
        )

        existing_companies = dict(
            conn.execute(select(tables["companies"].c.name, tables["companies"].c.company_id)).all()
        )
        new_companies = [c for c in dataset["companies"] if c["name"] not in existing_companies]
        if new_companies:
            conn.execute(pg_insert(tables["companies"]).values(new_companies))
        company_map = dict(
            conn.execute(select(tables["companies"].c.name, tables["companies"].c.company_id)).all()
        )

        comm_rows = [
            {
                "platform_id": platform_map[c["platform_name"]],
                "company_id": company_map[c["company_name"]],
                "external_id": c["external_id"],
                "url": c["url"],
                "created_at": c["created_at"],
            }
            for c in dataset["communities"]
        ]
        _batch_insert_ignore(conn, tables["communities"], comm_rows)
        comm_map = dict(
            conn.execute(
                select(tables["communities"].c.external_id, tables["communities"].c.community_id)
            ).all()
        )

        _batch_insert_ignore(conn, tables["topics"], dataset["topics"])
        topic_map = dict(
            conn.execute(select(tables["topics"].c.name, tables["topics"].c.topic_id)).all()
        )

        existing_campaigns = dict(
            conn.execute(
                select(tables["ad_campaigns"].c.name, tables["ad_campaigns"].c.campaign_id)
            ).all()
        )
        new_campaigns = [
            {
                "company_id": company_map[c["company_name"]],
                "name": c["name"],
                "start_date": c["start_date"],
                "end_date": c["end_date"],
                "budget": c["budget"],
                "leads_count": c["leads_count"],
                "revenue": c["revenue"],
            }
            for c in dataset["ad_campaigns"]
            if c["name"] not in existing_campaigns
        ]
        if new_campaigns:
            conn.execute(pg_insert(tables["ad_campaigns"]).values(new_campaigns))
        campaign_map = dict(
            conn.execute(
                select(tables["ad_campaigns"].c.name, tables["ad_campaigns"].c.campaign_id)
            ).all()
        )

        post_rows = [
            {
                "community_id": comm_map[row["community_ext_id"]],
                "campaign_id": campaign_map[row["campaign_name"]] if pd.notna(row["campaign_name"]) else None,
                "external_post_id": row["external_post_id"],
                "published_at": row["published_at"],
                "post_text": row["post_text"],
                "content_format": row["content_format"],
                "is_ad": bool(row["is_ad"]),
            }
            for row in posts_df.to_dict(orient="records")
        ]
        _batch_insert_ignore(conn, tables["posts"], post_rows, chunksize=BATCH_SIZE)
        post_map = {
            (cid, ext_pid): pid
            for pid, cid, ext_pid in conn.execute(
                select(
                    tables["posts"].c.post_id,
                    tables["posts"].c.community_id,
                    tables["posts"].c.external_post_id,
                )
            ).all()
        }

        post_topic_rows = [
            {
                "post_id": post_map[(comm_map[row["community_ext_id"]], row["external_post_id"])],
                "topic_id": topic_map[row["topic_name"]],
            }
            for row in dataset["post_topics"]
        ]
        _batch_insert_ignore(conn, tables["post_topics"], post_topic_rows, chunksize=BATCH_SIZE)

        response_ids: list[int] = []
        raw_pkgs = dataset["api_responses"]
        for start in range(0, len(raw_pkgs), 50):
            batch = raw_pkgs[start : start + 50]
            res = conn.execute(
                pg_insert(tables["api_responses"])
                .values(batch)
                .returning(tables["api_responses"].c.response_id)
            )
            response_ids.extend(row[0] for row in res.all())

        snapshot_rows = [
            {
                "post_id": post_map[(comm_map[row["community_ext_id"]], row["external_post_id"])],
                "response_id": response_ids[int(row["package_idx"])],
                "measured_at": row["measured_at"],
                "subscribers_count": int(row["subscribers_count"]),
                "views_count": int(row["views_count"]),
                "reach_count": int(row["reach_count"]),
                "likes_count": int(row["likes_count"]),
                "comments_count": int(row["comments_count"]),
                "reposts_count": int(row["reposts_count"]),
            }
            for row in snapshots_df.to_dict(orient="records")
        ]
        _batch_insert_ignore(conn, tables["metric_snapshots"], snapshot_rows, chunksize=BATCH_SIZE)

        conn.execute(text("SELECT refresh_latest_post_metrics();"))

    engine.dispose()