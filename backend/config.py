"""
config.py - 配置管理
职责：从环境变量读取配置，提供 Settings 单例
所属层：应用入口层
依据：06_开发环境初始化与代码骨架设计.md 第七章
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 数据库
    DB_HOST: str = "localhost"
    DB_PORT: int = 15432
    DB_NAME: str = "zgstat"
    DB_USER: str = "hi_zigong"
    DB_PASSWORD: str = ""

    # 连接池
    DB_POOL_MIN: int = 2
    DB_POOL_MAX: int = 10

    # 认证
    API_KEY: str = ""
    # JWT 签名密钥（V2.5.0；未配置时基于 API_KEY 派生）
    JWT_SECRET: str = ""

    # CORS
    CORS_ORIGINS: str = "*"

    # 应用
    APP_ENV: str = "production"
    APP_VERSION: str = "v2.7.0"

    # Schema（生产用 decor_template / decor_project，本地验证可改为 hi_zigong）
    DB_TEMPLATE_SCHEMA: str = "decor_template"
    DB_PROJECT_SCHEMA: str = "decor_project"

    class Config:
        env_file = ".env"

    @property
    def database_url(self) -> str:
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"


settings = Settings()
