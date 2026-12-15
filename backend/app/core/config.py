from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "EarlyGuard API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"  # development | staging | production
    SIMULATION_ENABLED: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Security & JWT
    SECRET_KEY: str = "earlyguard-dev-change-in-production-min-32-chars-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 240
    AUTH_RATE_LIMIT_PER_MINUTE: int = 60

    # Database:
    # - WAMP MySQL: mysql+pymysql://root:@127.0.0.1:3306/earlyguard
    # - PostgreSQL+PostGIS: postgresql+psycopg://earlyguard:pass@localhost:5432/earlyguard
    # - Local SQLite fallback: sqlite:///./earlyguard.db
    DATABASE_URL: str = "sqlite:///./earlyguard.db"

    # Redis & MQTT
    REDIS_URL: str = ""
    MQTT_BROKER_HOST: str = ""
    MQTT_BROKER_PORT: int = 1883
    MQTT_TOPIC_PREFIX: str = "earlyguard/v1"

    # Global readiness defaults (Uganda initial configuration; extensible globally)
    DEFAULT_COUNTRY_CODE: str = "UG"
    DEFAULT_TIMEZONE: str = "Africa/Kampala"
    DEFAULT_LANGUAGE: str = "en"
    SUPPORTED_LANGUAGES: List[str] = ["en", "ttj", "lhx"]  # English, Rutooro, Lhukonzo
    DEFAULT_UNITS: str = "metric"
    SENSOR_STALE_MINUTES: int = 45
    CRASH_CANCEL_WINDOW_SECONDS: int = 30

    # CORS
    CORS_ORIGINS: List[str] = ["*"]

    # Huawei Cloud / Edge Integration (blank = honest unattached adapter state)
    HUAWEI_MINDSPORE_MODEL_DIR: str = ""
    HUAWEI_ASCEND_GATEWAY_URL: str = ""
    HUAWEI_MODELARTS_ENDPOINT: str = ""
    HUAWEI_IOTDA_ENDPOINT: str = ""
    HUAWEI_CLOUD_AK: str = ""
    HUAWEI_CLOUD_SK: str = ""
    HUAWEI_PROJECT_ID: str = ""

    # Notification Providers (blank = local adapter)
    FCM_CREDENTIALS_PATH: str = ""
    SMS_GATEWAY_URL: str = ""
    SMS_API_KEY: str = ""
    VOICE_GATEWAY_URL: str = ""
    USSD_GATEWAY_URL: str = ""

    # Uploads
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_BYTES: int = 5 * 1024 * 1024  # 5 MB

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql")

    @property
    def is_mysql(self) -> bool:
        return self.DATABASE_URL.startswith("mysql")

    @property
    def database_dialect_label(self) -> str:
        if self.is_mysql:
            return "mysql_wamp"
        if self.is_postgres:
            return "postgresql_postgis"
        return "sqlite_local"


@lru_cache
def get_settings() -> Settings:
    return Settings()
