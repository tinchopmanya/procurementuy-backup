from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    project_name: str = "procurement-uy"
    environment: str = "local"
    log_level: str = "INFO"
    database_url: str = Field(
        default="postgresql+psycopg://procurement:procurement@localhost:5432/procurement_uy",
        alias="DATABASE_URL",
    )
    postgres_schema: str = Field(default="public", alias="POSTGRES_SCHEMA")
    neo4j_uri: str = Field(default="neo4j://localhost:7687", alias="NEO4J_URI")
    neo4j_user: str = Field(default="neo4j", alias="NEO4J_USER")
    neo4j_password: str = Field(default="procurementneo4j", alias="NEO4J_PASSWORD")
    neo4j_database: str = Field(default="neo4j", alias="NEO4J_DATABASE")
    discovery_immediate_download_max_mb: int = Field(default=25, alias="DISCOVERY_IMMEDIATE_DOWNLOAD_MAX_MB")
    discovery_large_file_threshold_mb: int = Field(default=100, alias="DISCOVERY_LARGE_FILE_THRESHOLD_MB")
    discovery_sample_only_threshold_mb: int = Field(default=250, alias="DISCOVERY_SAMPLE_ONLY_THRESHOLD_MB")
    http_timeout_seconds: int = Field(default=60, alias="HTTP_TIMEOUT_SECONDS")
    rupe_dataset_package_id: str = Field(
        default="arce-registro-unico-de-proveedores-del-estado-rupe-2026",
        alias="RUPE_DATASET_PACKAGE_ID",
    )
    rupe_sync_batch_size: int = Field(default=5000, alias="RUPE_SYNC_BATCH_SIZE")
    arce_historic_dataset_package_id: str = Field(
        default="arce-datos-historicos-de-compras",
        alias="ARCE_HISTORIC_DATASET_PACKAGE_ID",
    )
    bcu_fx_url: str = Field(
        default="https://www.bcu.gub.uy/Estadisticas-e-Indicadores/Paginas/Cotizaciones.aspx",
        alias="BCU_FX_URL",
    )
    dgi_wsdl_url: str = Field(
        default="https://serviciosdp.dgi.gub.uy:6491/RUTWSPGetEntidad/servlet/arutpersonagetentidad",
        alias="DGI_WSDL_URL",
    )
    dgi_cache_ttl_hours: int = Field(default=24, alias="DGI_CACHE_TTL_HOURS")
    default_workspace_slug: str = Field(default="local-dev", alias="DEFAULT_WORKSPACE_SLUG")
    default_workspace_name: str = Field(default="Local Development Workspace", alias="DEFAULT_WORKSPACE_NAME")
    default_auth_provider: str = Field(default="dev_local", alias="DEFAULT_AUTH_PROVIDER")
    default_auth_subject: str = Field(default="local-dev-user", alias="DEFAULT_AUTH_SUBJECT")
    enable_dev_workspace_bootstrap: bool = Field(default=True, alias="ENABLE_DEV_WORKSPACE_BOOTSTRAP")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
