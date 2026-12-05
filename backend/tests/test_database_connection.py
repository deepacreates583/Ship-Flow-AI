from sqlalchemy import text

from app.database.database import engine


def test_postgresql_connection():
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database()")
        )

        database_name = result.scalar_one()

        assert database_name == "shipflow_ai"
