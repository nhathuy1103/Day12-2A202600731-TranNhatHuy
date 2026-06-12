"""Static production-readiness checks for the Day 12 final project."""
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent


def main() -> int:
    checks = {
        "required files": all((ROOT / path).exists() for path in [
            "Dockerfile",
            "docker-compose.yml",
            ".dockerignore",
            ".env.example",
            "requirements.txt",
            "app/main.py",
            "app/config.py",
            "app/auth.py",
            "app/rate_limiter.py",
            "app/cost_guard.py",
            "utils/mock_llm.py",
        ]),
        "multi-stage Dockerfile": (ROOT / "Dockerfile").read_text().count("FROM ") >= 2,
        "non-root container": "USER agent" in (ROOT / "Dockerfile").read_text(),
        "healthcheck": "HEALTHCHECK" in (ROOT / "Dockerfile").read_text(),
        "Redis service": "redis:" in (ROOT / "docker-compose.yml").read_text(),
        "Nginx service": "nginx:" in (ROOT / "docker-compose.yml").read_text(),
        "API key authentication": "verify_api_key" in (ROOT / "app/main.py").read_text(),
        "rate limit 10/min": 'RATE_LIMIT_PER_MINUTE", "10"' in (ROOT / "app/config.py").read_text(),
        "monthly budget 10 USD": 'MONTHLY_BUDGET_USD", "10.0"' in (ROOT / "app/config.py").read_text(),
        "Redis-backed history": "_redis.lrange" in (ROOT / "app/storage.py").read_text(),
        "graceful lifespan shutdown": "graceful_shutdown" in (ROOT / "app/main.py").read_text(),
    }

    for name, passed in checks.items():
        print(f"[{'PASS' if passed else 'FAIL'}] {name}")
    passed = sum(checks.values())
    print(f"\nResult: {passed}/{len(checks)} checks passed")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
