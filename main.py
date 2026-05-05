import argparse

from src.pipeline import VN30Pipeline
from src.utils.logger import setup_logger
from src.storage.db_manager import DBManager


logger = setup_logger("main")


def parse_args():
    parser = argparse.ArgumentParser(description="VN30 news crawler pipeline")
    parser.add_argument("step", nargs="?", default="all", choices=["init", "collect", "download", "extract", "all"])
    parser.add_argument("--limit", type=int, default=100)
    return parser.parse_args()


def main():
    args = parse_args()
    pipeline = VN30Pipeline()
    db = DBManager()

    if args.step in {"init", "collect", "download", "extract", "all"}:
        # Fail fast if DB connection itself is broken.
        if not db.test_connection():
            raise RuntimeError(f"Database connection failed: {db.last_error}")

    if args.step == "init":
        pipeline.init()
        return
    if args.step == "collect":
        pipeline.init()
        pipeline.collect()
        return
    if args.step == "download":
        pipeline.init()
        pipeline.download(limit=args.limit)
        return
    if args.step == "extract":
        pipeline.init()
        pipeline.extract(limit=args.limit)
        return

    result = pipeline.run_all()
    logger.info(f"Pipeline result: {result}")


if __name__ == "__main__":
    main()
