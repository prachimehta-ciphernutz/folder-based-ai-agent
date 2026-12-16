from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_provider: str = Field(default="gemini", alias="LLM_PROVIDER")
    llm_model: str = Field(default="gemini-3.1-flash-lite", alias="LLM_MODEL")
    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")

    workspace_path: str = Field(default="./workspace", alias="WORKSPACE_PATH")
    mcpfs_mount_path: str = Field(default="/tmp/openai-docs", alias="MCPFS_MOUNT_PATH")

    @property
    def project_root(self) -> Path:
        return PROJECT_ROOT

    @property
    def workspace_dir(self) -> Path:
        path = Path(self.workspace_path)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        return path.resolve()

    @property
    def mcpfs_mount_dir(self) -> Path:
        return Path(self.mcpfs_mount_path).expanduser().resolve()

    @property
    def mcpfs_tools_dir(self) -> Path:
        return self.mcpfs_mount_dir / "tools"

    @property
    def reports_dir(self) -> Path:
        return (PROJECT_ROOT / "reports").resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
