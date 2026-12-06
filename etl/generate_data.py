from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any
import numpy as np

from config import settings


RANDOM_SEED = settings.RANDOM_SEED


COMPANIES_SPEC = [
    ("ТехноСфера", "IT и облачные сервисы", "large"),
    ("Аврора Ритейл", "Электронная коммерция", "large"),
    ("ФинПоток", "Финтех", "large"),
    ("ВкусМаркет", "Доставка продуктов", "medium"),
    ("ЭкоДом", "Товары для дома", "medium"),
    ("СкиллАп Академия", "EdTech", "medium"),
    ("ВелоДрайв", "Спорт и активный отдых", "medium"),
    ("КофеКрафт", "HoReCa", "small"),
    ("ПиксельСтудио", "Дизайн и маркетинг", "small"),
    ("Зелёный Сад", "Локальный ритейл", "small"),
]

TOPICS_SPEC = [
    ("Кейсы и разборы", 1.18, "applied"),
    ("Инструкции и гайды", 1.15, "applied"),
    ("Интерактив и конкурсы", 1.22, "applied"),
    ("Обзоры продуктов", 1.05, "applied"),
    ("Закулисье и команда", 1.00, "brand"),
    ("Отзывы клиентов", 1.04, "brand"),
    ("Новости отрасли", 0.92, "brand"),
    ("Прямое промо и акции", 0.78, "promo"),
]

FORMAT_CONFIG = {
    "video": {
        "base_er": 0.0715,
        "text_mean": 248,
        "text_std": 65,
        "text_min": 60,
        "text_max": 480,
        "len_slope": -0.02,
        "reach_ratio": 0.30,
    },
    "poll": {
        "base_er": 0.0680,
        "text_mean": 205,
        "text_std": 55,
        "text_min": 50,
        "text_max": 400,
        "len_slope": -0.02,
        "reach_ratio": 0.32,
    },
    "mixed": {
        "base_er": 0.0535,
        "text_mean": 560,
        "text_std": 150,
        "text_min": 180,
        "text_max": 1050,
        "len_slope": -0.07,
        "reach_ratio": 0.34,
    },
    "photo": {
        "base_er": 0.0397,
        "text_mean": 545,
        "text_std": 160,
        "text_min": 140,
        "text_max": 1050,
        "len_slope": -0.06,
        "reach_ratio": 0.27,
    },
    "text": {
        "base_er": 0.0115,
        "text_mean": 1710,
        "text_std": 460,
        "text_min": 650,
        "text_max": 3000,
        "len_slope": -0.18,
        "reach_ratio": 0.25,
    },
}

SUBSCRIBERS_BY_SCALE = {
    "small": (16_000, 26_000),
    "medium": (26_000, 39_000),
    "large": (38_000, 52_000),
}

SNAPSHOT_OFFSETS_HOURS = [1, 3, 6, 12, 24, 48, 72, 120, 168, 336]
SNAPSHOT_PROGRESS = [0.18, 0.32, 0.46, 0.60, 0.74, 0.84, 0.90, 0.95, 0.98, 1.00]

SAMPLE_SENTENCES = [
    "Разбираем практические результаты последнего месяца и делимся ключевыми метриками. ",
    "В этом материале собрали пошаговый чек-лист, который помогает сократить затраты времени. ",
    "Аудитория чаще всего реагирует на наглядные примеры, короткие выводы и конкретные цифры. ",
    "Расскажите в комментариях, какой формат публикаций оказался для вас наиболее полезным. ",
    "Мы протестировали несколько гипотез в сообществе и зафиксировали устойчивый рост охвата. ",
]


def _build_post_text(target_len: int, rng: np.random.Generator) -> str:
    chunks: list[str] = []
    total = 0
    while total < target_len:
        sentence = SAMPLE_SENTENCES[int(rng.integers(0, len(SAMPLE_SENTENCES)))]
        chunks.append(sentence)
        total += len(sentence)
    return "".join(chunks)[:target_len].rstrip() or "Пост"


def _time_multiplier(dt: datetime) -> float:
    weekday = dt.isoweekday()  # 1=Mon .. 7=Sun
    hour = dt.hour
    if weekday <= 5:
        if 11 <= hour <= 14:
            return 1.16
        if 18 <= hour <= 21:
            return 1.20
        if 9 <= hour <= 17:
            return 1.03
        return 0.82
    if 12 <= hour <= 19:
        return 0.93
    return 0.78


def generate_synthetic_dataset(seed: int = RANDOM_SEED) -> dict[str, Any]:
    """Генерирует справочники и сырые VK-подобные JSON-выгрузки (4000 постов, 40000 срезов)."""
    rng = np.random.default_rng(seed)

    platforms = [
        {"name": "ВКонтакте", "api_base_url": "https://api.vk.com/method"},
    ]

    companies = [
        {"name": name, "industry": industry, "business_scale": scale}
        for name, industry, scale in COMPANIES_SPEC
    ]

    topics = [{"name": name} for name, _, _ in TOPICS_SPEC]
    topic_weights = {name: mult for name, mult, _ in TOPICS_SPEC}
    topic_names = [name for name, _, _ in TOPICS_SPEC]

    # 20 сообществ (по 2 на компанию)
    communities: list[dict[str, Any]] = []
    community_base_subs: dict[str, int] = {}
    for comp_idx, comp in enumerate(companies, start=1):
        low, high = SUBSCRIBERS_BY_SCALE[comp["business_scale"]]
        for sub_idx in range(1, 3):
            ext_id = f"club_{100000 + comp_idx * 10 + sub_idx}"
            communities.append(
                {
                    "platform_name": "ВКонтакте",
                    "company_name": comp["name"],
                    "external_id": ext_id,
                    "url": f"https://vk.com/{ext_id}",
                    "created_at": date(2020 + (comp_idx % 4), (sub_idx * 3) % 12 + 1, 15),
                }
            )
            community_base_subs[ext_id] = int(rng.integers(low, high))

    # 40 рекламных кампаний (по 4 на компанию: 2 прикладных + 2 прямых промо)
    ad_campaigns: list[dict[str, Any]] = []
    campaigns_by_company: dict[str, list[str]] = {c["name"]: [] for c in companies}
    campaign_templates = [
        ("Прикладной гайд и кейсы — Q1", date(2025, 12, 1), date(2026, 2, 28), "applied"),
        ("Прямое промо — Весна", date(2026, 3, 1), date(2026, 5, 31), "promo"),
        ("Образовательная рубрика — Лето", date(2026, 6, 1), date(2026, 8, 31), "applied"),
        ("Распродажа и акции — Осень", date(2026, 9, 1), date(2026, 11, 30), "promo"),
    ]
    for comp in companies:
        scale_factor = {"small": 0.6, "medium": 1.0, "large": 1.6}[comp["business_scale"]]
        for camp_title, start_d, end_d, kind in campaign_templates:
            budget = round(float(rng.uniform(45_000, 140_000) * scale_factor), 2)
            if kind == "applied":
                cpl = float(rng.uniform(320, 620))
                romi_mult = float(rng.uniform(1.85, 3.10))
            else:
                cpl = float(rng.uniform(750, 1_350))
                romi_mult = float(rng.uniform(0.95, 1.65))
            leads = max(10, int(round(budget / cpl)))
            revenue = round(budget * romi_mult, 2)
            full_name = f"{comp['name']}: {camp_title}"
            ad_campaigns.append(
                {
                    "company_name": comp["name"],
                    "name": full_name,
                    "start_date": start_d,
                    "end_date": end_d,
                    "budget": budget,
                    "leads_count": leads,
                    "revenue": revenue,
                }
            )
            campaigns_by_company[comp["name"]].append(full_name)

    formats_list = list(FORMAT_CONFIG.keys())
    posts_meta: list[dict[str, Any]] = []
    post_topics_meta: list[dict[str, str]] = []

    period_start = datetime(2025, 12, 1, 0, 0, 0)
    total_days = 365  # 2025-12-01 .. 2026-11-30

    for comm in communities:
        ext_comm_id = comm["external_id"]
        comp_name = comm["company_name"]
        comp_campaigns = campaigns_by_company[comp_name]
        base_subs = community_base_subs[ext_comm_id]

        comm_formats = np.repeat(formats_list, 40)
        rng.shuffle(comm_formats)

        for idx, fmt in enumerate(comm_formats, start=1):
            cfg = FORMAT_CONFIG[fmt]
            ext_post_id = f"{ext_comm_id}_post_{idx:04d}"

            month_slot = (idx - 1) % 12
            day_offset = int((month_slot * 30.4) + rng.integers(0, 28)) % total_days
            hour = int(rng.choice(range(8, 23)))
            minute = int(rng.integers(0, 60))
            pub_dt = period_start + timedelta(days=day_offset, hours=hour, minutes=minute)

            is_ad = bool(rng.random() < 0.20)
            campaign_name = None
            if is_ad:
                q_idx = min(3, month_slot // 3)
                campaign_name = comp_campaigns[q_idx]

            if fmt in ("photo", "video") and rng.random() < 0.01:
                post_text = None
                text_len = 0
            else:
                target_len = int(
                    np.clip(
                        rng.normal(cfg["text_mean"], cfg["text_std"]),
                        cfg["text_min"],
                        cfg["text_max"],
                    )
                )
                post_text = _build_post_text(target_len, rng)
                text_len = len(post_text)

            n_topics = 1 if rng.random() < 0.65 else 2
            chosen_topics = list(rng.choice(topic_names, size=n_topics, replace=False))
            for t_name in chosen_topics:
                post_topics_meta.append(
                    {
                        "community_ext_id": ext_comm_id,
                        "external_post_id": ext_post_id,
                        "topic_name": t_name,
                    }
                )

            topic_mult = float(np.mean([topic_weights[t] for t in chosen_topics]))
            time_mult = _time_multiplier(pub_dt)
            z_len = (text_len - cfg["text_mean"]) / max(cfg["text_std"], 1)
            len_mult = float(np.clip(1.0 + cfg["len_slope"] * z_len, 0.35, 1.85))
            noise = float(np.clip(rng.normal(1.0, 0.14), 0.55, 1.55))

            subs_growth = 1.0 + 0.08 * (day_offset / total_days)
            final_subs = int(round(base_subs * subs_growth))

            final_er = max(0.002, cfg["base_er"] * topic_mult * time_mult * len_mult * noise)
            total_reactions = max(1, int(round(final_subs * final_er)))

            likes = int(round(total_reactions * rng.uniform(0.70, 0.80)))
            comments = int(round(total_reactions * rng.uniform(0.10, 0.16)))
            reposts = max(0, total_reactions - likes - comments)

            ad_reach_mult = float(rng.uniform(2.0, 2.2)) if is_ad else 1.0
            reach_noise = float(np.clip(rng.normal(1.0, 0.12), 0.70, 1.35))
            final_reach = max(
                total_reactions * 3,
                int(round(final_subs * cfg["reach_ratio"] * ad_reach_mult * reach_noise)),
            )
            final_views = int(round(final_reach * rng.uniform(1.15, 1.45)))

            posts_meta.append(
                {
                    "community_ext_id": ext_comm_id,
                    "campaign_name": campaign_name,
                    "external_post_id": ext_post_id,
                    "published_at": pub_dt,
                    "post_text": post_text,
                    "content_format": fmt,
                    "is_ad": is_ad,
                    "final_subs": final_subs,
                    "final_views": final_views,
                    "final_reach": final_reach,
                    "final_likes": likes,
                    "final_comments": comments,
                    "final_reposts": reposts,
                }
            )

    raw_api_packages: list[dict[str, Any]] = []
    posts_by_comm: dict[str, list[dict[str, Any]]] = {}
    for p in posts_meta:
        posts_by_comm.setdefault(p["community_ext_id"], []).append(p)

    for ext_comm_id, comm_posts in posts_by_comm.items():
        for wave_idx, (hours_offset, progress) in enumerate(
            zip(SNAPSHOT_OFFSETS_HOURS, SNAPSHOT_PROGRESS)
        ):
            for chunk_start in range(0, len(comm_posts), 100):
                chunk = comm_posts[chunk_start : chunk_start + 100]
                items: list[dict[str, Any]] = []
                for p in chunk:
                    measured_dt = p["published_at"] + timedelta(hours=hours_offset)
                    subs_now = int(round(p["final_subs"] * (0.985 + 0.015 * progress)))
                    views_now = int(round(p["final_views"] * progress))
                    reach_now = int(round(p["final_reach"] * progress))
                    likes_now = int(round(p["final_likes"] * progress))
                    comments_now = int(round(p["final_comments"] * progress))
                    reposts_now = int(round(p["final_reposts"] * progress))

                    likes_val: Any = str(likes_now) if (wave_idx == 0 and rng.random() < 0.05) else likes_now
                    reposts_val: Any = None if (wave_idx == 0 and rng.random() < 0.01) else reposts_now

                    item = {
                        "id": p["external_post_id"],
                        "owner_id": ext_comm_id,
                        "date": int(p["published_at"].timestamp()),
                        "measured_at": int(measured_dt.timestamp()),
                        "text": p["post_text"],
                        "post_type": p["content_format"],
                        "marked_as_ads": 1 if p["is_ad"] else 0,
                        "campaign_name": p["campaign_name"],
                        "subscribers": subs_now,
                        "views": {"count": views_now},
                        "reach": {"count": reach_now},
                        "likes": {"count": likes_val},
                        "comments": {"count": comments_now},
                        "reposts": {"count": reposts_val},
                    }
                    items.append(item)

                if chunk_start == 0 and wave_idx == 0 and items:
                    items.append(dict(items[0]))

                raw_api_packages.append(
                    {
                        "fetched_at": datetime(2026, 12, 1, 10, 0, 0) + timedelta(minutes=len(raw_api_packages)),
                        "status_code": 200,
                        "raw_payload": {
                            "response": {
                                "count": len(items),
                                "items": items,
                            }
                        },
                    }
                )

    return {
        "platforms": platforms,
        "companies": companies,
        "communities": communities,
        "topics": topics,
        "ad_campaigns": ad_campaigns,
        "post_topics": post_topics_meta,
        "api_responses": raw_api_packages,
    }