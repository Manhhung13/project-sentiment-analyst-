import os
import time

from sqlalchemy import create_engine, text


def main():
    db_url = (
        f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
        f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    )
    engine = create_engine(db_url, connect_args={"connect_timeout": 10})
    print(f"Checking DB at {os.getenv('DB_HOST')}:{os.getenv('DB_PORT')} / {os.getenv('DB_NAME')} as {os.getenv('DB_USER')}")

    for attempt in range(30):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("DB ready")
            return
        except Exception as exc:
            print(f"Waiting for DB... attempt {attempt + 1}: {exc}")
            time.sleep(2)

    raise SystemExit("DB not ready")


if __name__ == "__main__":
    main()
