"""Commands for local setup, migrations, API and independent worker."""

import argparse
import logging
import secrets
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=["init-local", "migrate", "serve", "worker", "scheduler", "dispatcher", "health", "monitor"],
    )
    parser.add_argument("--once", action="store_true", help="Run one bounded work cycle")
    parser.add_argument("--role", choices=["worker", "scheduler", "dispatcher"])
    parser.add_argument("--host", default="127.0.0.1", choices=["127.0.0.1", "0.0.0.0"])
    parser.add_argument("--port", default=8010, type=int)
    parser.add_argument("--interval", default=60, type=int, help="monitor: seconds between checks")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    if args.command == "init-local":
        path = Path(".env")
        password = secrets.token_hex(24)
        try:
            with path.open("x", encoding="utf-8") as output:
                output.write(
                    f"DRIFTWATCH_API_KEY={secrets.token_hex(32)}\nDRIFTWATCH_DB_PASSWORD={password}\nDRIFTWATCH_DATABASE_URL=postgresql+psycopg://driftwatch:{password}@127.0.0.1:54329/driftwatch\n"
                )
        except FileExistsError:
            print("Existing .env retained; no credentials were overwritten.")
        else:
            print("Created ignored .env. Keep its API key private; no credentials are printed.")
        return 0

    from dotenv import load_dotenv

    load_dotenv(override=False)
    from .config import Settings

    settings = Settings.from_env()
    if args.command == "migrate":
        from .database import upgrade_database

        upgrade_database(settings.database_url)
        print("Database migrations applied.")
    elif args.command == "serve":
        import uvicorn

        from .api import create_app

        uvicorn.run(create_app(settings), host=args.host, port=args.port)
    elif args.command == "monitor":
        from .runtime_checks import run_monitor
        from .storage import JobStore

        logging.basicConfig(level=logging.INFO)
        store = JobStore(settings)
        try:
            run_monitor(store, interval=max(10, args.interval), once=args.once)
        except KeyboardInterrupt:
            pass
        finally:
            store.close()
    elif args.command in {"worker", "scheduler", "dispatcher", "health"}:
        from .operations import Operations
        from .storage import JobStore

        logging.basicConfig(level=logging.INFO)
        store = JobStore(settings)
        try:
            if args.command == "health":
                if not args.role:
                    parser.error("health requires --role")
                return 0 if store.ready() and Operations(store).health()["roles"][args.role] else 1
            elif args.command == "worker":
                from .worker import run_forever, run_once

                run_once(store) if args.once else run_forever(store)
            elif args.command == "scheduler":
                from .scheduler import run_forever

                Operations(store).tick() if args.once else run_forever(store)
            else:
                from .dispatcher import dispatch_once, run_forever

                dispatch_once(store) if args.once else run_forever(store)
        except KeyboardInterrupt:
            pass
        finally:
            store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
