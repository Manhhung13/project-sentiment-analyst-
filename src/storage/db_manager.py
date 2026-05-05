import os
import traceback
from sqlalchemy import create_engine, text
from src.models.schema import TABLES_SCHEMA
from src.utils.logger import setup_logger


logger = setup_logger("DB_Manager")


class DBManager:
    def __init__(self):
        self.db_url = (
            f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
            f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
        )
        self.last_error = None
        self.last_query = None
        self.engine = create_engine(
            self.db_url,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
            connect_args={"connect_timeout": 10},
        )

    def test_connection(self) -> bool:
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            self.last_error = None
            return True
        except Exception:
            self.last_error = traceback.format_exc()
            logger.exception("Database connectivity check failed")
            return False

    def execute_query(self, query, params=None):
        self.last_query = query.strip().splitlines()[0][:120]
        try:
            with self.engine.begin() as conn:
                result = conn.execute(text(query), params or {})
            self.last_error = None
            rowcount = result.rowcount if result is not None else 0
            if rowcount is None or rowcount < 0:
                return 0
            return rowcount
        except Exception as e:
            self.last_error = traceback.format_exc()
            logger.exception(f"SQL error while running query: {e}")
            return -1

    def fetch_all(self, query, params=None):
        with self.engine.connect() as conn:
            result = conn.execute(text(query), params or {})
            return [dict(row._mapping) for row in result]

    def fetch_one(self, query, params=None):
        rows = self.fetch_all(query, params)
        return rows[0] if rows else None

    def init_system(self):
        logger.info("Initializing database schema")
        logger.info("Testing database connectivity before schema apply")
        if not self.test_connection():
            raise RuntimeError(f"Database connectivity check failed: {self.last_error}")
        for idx, query in enumerate(TABLES_SCHEMA, start=1):
            logger.info(f"Applying schema step {idx}/{len(TABLES_SCHEMA)}")
            ok = self.execute_query(query)
            if ok < 0:
                raise RuntimeError(
                    f"Schema step {idx} failed on query '{self.last_query}': {self.last_error}"
                )
        logger.info("Database schema initialized")
