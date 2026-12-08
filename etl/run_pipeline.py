import time

from generate_data import generate_synthetic_dataset
from transform import transform_api_packages
from load import load_to_postgres
from verify import run_verification


def main() -> None:
    t0 = time.perf_counter()

    print("[1/4] Генерация синтетических данных (VK wall.get + кампании)...")
    dataset = generate_synthetic_dataset()
    print(f"      Сформировано пакетов API: {len(dataset['api_responses'])}")

    print("[2/4] Трансформация, очистка и дедупликация в pandas...")
    posts_df, snapshots_df, stats = transform_api_packages(dataset["api_responses"])
    print(
        f"      Сырых записей: {stats['raw_items']:,} | "
        f"Удалено дублей: {stats['duplicates_removed']} | "
        f"Заполнено пропусков счетчиков: {stats['missing_counters_fixed']}"
    )
    print(
        f"      Готово к загрузке -> posts: {stats['unique_posts']:,}, "
        f"metric_snapshots: {stats['unique_snapshots']:,}"
    )

    print("[3/4] Транзакционная батч-загрузка в PostgreSQL под ролью etl_loader...")
    load_to_postgres(dataset, posts_df, snapshots_df)
    print("      Данные загружены, mv_latest_post_metrics обновлена.")

    print("[4/4] Контрольная сверка данных...")
    run_verification()

    elapsed = time.perf_counter() - t0
    print(f"\nETL-конвейер успешно завершён за {elapsed:.2f} сек.")


if __name__ == "__main__":
    main()