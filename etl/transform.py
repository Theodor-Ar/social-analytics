from __future__ import annotations

from typing import Any
import pandas as pd


def transform_api_packages(
    raw_packages: list[dict[str, Any]],
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """
    Этап Transform (раздел 2.3):
    1. Разворачивает вложенные JSON-ответы VK wall.get в плоские DataFrame.
    2. Конвертирует Unix Timestamp -> TIMESTAMP и строковые числа -> int.
    3. Заполняет пропуски в счетчиках нулями, сохраняя NULL в необязательных полях.
    4. Удаляет дубликаты по внешнему коду поста и паре (пост, дата замера).
    """
    flat_rows: list[dict[str, Any]] = []

    for pkg_idx, pkg in enumerate(raw_packages):
        items = pkg["raw_payload"].get("response", {}).get("items", [])
        for item in items:
            flat_rows.append(
                {
                    "package_idx": pkg_idx,
                    "community_ext_id": item.get("owner_id"),
                    "external_post_id": str(item.get("id")),
                    "campaign_name": item.get("campaign_name"),
                    "published_unix": item.get("date"),
                    "measured_unix": item.get("measured_at"),
                    "post_text": item.get("text"),
                    "content_format": item.get("post_type"),
                    "is_ad": bool(item.get("marked_as_ads", 0)),
                    "subscribers_count": item.get("subscribers"),
                    "views_count": (item.get("views") or {}).get("count"),
                    "reach_count": (item.get("reach") or {}).get("count"),
                    "likes_count": (item.get("likes") or {}).get("count"),
                    "comments_count": (item.get("comments") or {}).get("count"),
                    "reposts_count": (item.get("reposts") or {}).get("count"),
                }
            )

    df = pd.DataFrame(flat_rows)
    raw_count = len(df)

    df["published_at"] = pd.to_datetime(df["published_unix"], unit="s")
    df["measured_at"] = pd.to_datetime(df["measured_unix"], unit="s")

    counter_cols = [
        "subscribers_count",
        "views_count",
        "reach_count",
        "likes_count",
        "comments_count",
        "reposts_count",
    ]
    missing_counters_fixed = int(df[counter_cols].isna().sum().sum())
    for col in counter_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).clip(lower=0).astype(int)

    df["campaign_name"] = df["campaign_name"].where(df["campaign_name"].notna(), None)
    df["post_text"] = df["post_text"].where(df["post_text"].notna(), None)

    posts_df = (
        df[
            [
                "community_ext_id",
                "campaign_name",
                "external_post_id",
                "published_at",
                "post_text",
                "content_format",
                "is_ad",
            ]
        ]
        .drop_duplicates(subset=["community_ext_id", "external_post_id"], keep="first")
        .reset_index(drop=True)
    )

    snapshots_df = (
        df[
            [
                "package_idx",
                "community_ext_id",
                "external_post_id",
                "measured_at",
                "subscribers_count",
                "views_count",
                "reach_count",
                "likes_count",
                "comments_count",
                "reposts_count",
            ]
        ]
        .drop_duplicates(
            subset=["community_ext_id", "external_post_id", "measured_at"],
            keep="last",
        )
        .reset_index(drop=True)
    )

    stats = {
        "raw_items": raw_count,
        "duplicates_removed": raw_count - len(snapshots_df),
        "missing_counters_fixed": missing_counters_fixed,
        "unique_posts": len(posts_df),
        "unique_snapshots": len(snapshots_df),
    }
    return posts_df, snapshots_df, stats