from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_title: str = "STAC Explorer"
    cors_origins: list[str] = ["http://localhost:5173"]
    download_dir: str = "./downloads"

    model_config = {"env_prefix": "STAC_EXPLORER_"}


settings = Settings()
