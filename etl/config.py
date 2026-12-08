from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    BATCH_SIZE: int = 2000
    RANDOM_SEED: int = 42

    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str
    ETL_LOADER_USER: str = "etl_loader"
    ETL_LOADER_PASSWORD: SecretStr

    @property
    def DB_URL(self) -> URL:
        return URL.create(
            drivername="postgresql+psycopg2",
            username=self.ETL_LOADER_USER,
            password=self.ETL_LOADER_PASSWORD.get_secret_value(),
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        )

    model_config = SettingsConfigDict(
        env_file='.env', env_file_encoding='utf-8', extra='ignore'
    )


settings = Settings()