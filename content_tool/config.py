"""环境配置"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    deepseek_api_key: str = ""
    deepseek_model: str = "deepseek-chat"
    database_path: str = "data/content_tool.db"
    output_dir: str = "data/output"
    baidu_keyword_tool_path: str = ""
    min_keyword_volume: int = 1000
    min_kqs_score: int = 60
    batch_concurrency: int = 3
    critic_pass_score: float = 7.0
    ai_disclaimer: bool = True

    @property
    def db_path(self) -> Path:
        p = Path(self.database_path)
        return p if p.is_absolute() else ROOT_DIR / p

    @property
    def output_path(self) -> Path:
        p = Path(self.output_dir)
        return p if p.is_absolute() else ROOT_DIR / p

    @property
    def templates_path(self) -> Path:
        return ROOT_DIR / "data" / "templates"

    def validate_api_key(self) -> None:
        if not self.openai_api_key and not self.deepseek_api_key:
            raise ValueError("请设置 OPENAI_API_KEY 或 DEEPSEEK_API_KEY")


settings = Settings()
