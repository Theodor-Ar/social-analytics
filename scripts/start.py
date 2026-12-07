import subprocess
import time
import urllib.request
import webbrowser

SUPERSET_HEALTH = "http://localhost:8088/health"
PGADMIN_HEALTH = "http://localhost:5050/misc/ping"

URLS_TO_OPEN = [
    "http://localhost:8088/superset/dashboard/social-analytics/",
    "http://localhost:5050/",
]


def wait_for_service(name: str, url: str, timeout: int = 120) -> bool:
    print(f"Ожидание запуска {name} ({url})...")
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as resp:
                if resp.status == 200:
                    print(f"{name} готов.")
                    return True
        except Exception:
            time.sleep(2)
    print(f"Таймаут ожидания {name} ({timeout} сек).")
    return False


def main() -> None:
    subprocess.run(["docker", "compose", "up", "-d"], check=True)

    wait_for_service("Superset", SUPERSET_HEALTH)
    wait_for_service("pgAdmin 4", PGADMIN_HEALTH)

    for url in URLS_TO_OPEN:
        webbrowser.open_new_tab(url)


if __name__ == "__main__":
    main()