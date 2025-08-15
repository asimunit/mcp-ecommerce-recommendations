import os
from typing import Optional
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    # Database Configuration
    postgres_host: str = os.getenv("POSTGRES_HOST", "localhost")
    postgres_port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    postgres_db: str = os.getenv("POSTGRES_DB", "ecommerce_mcp")
    postgres_user: str = os.getenv("POSTGRES_USER", "postgres")
    postgres_password: str = os.getenv("POSTGRES_PASSWORD", "password")

    # Elasticsearch Configuration
    elasticsearch_host: str = os.getenv("ELASTICSEARCH_HOST", "localhost")
    elasticsearch_port: int = int(os.getenv("ELASTICSEARCH_PORT", "9200"))
    elasticsearch_index_prefix: str = os.getenv("ELASTICSEARCH_INDEX_PREFIX",
                                                "ecommerce")

    # FAISS Configuration
    faiss_index_path: str = os.getenv("FAISS_INDEX_PATH",
                                      "./data/faiss_indexes/")
    faiss_dimension: int = int(os.getenv("FAISS_DIMENSION", "1024"))

    # AI Configuration
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    embedding_model: str = os.getenv("EMBEDDING_MODEL",
                                     "mixedbread-ai/mxbai-embed-large-v1")
    embedding_batch_size: int = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))

    # API Configuration
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))
    debug: bool = os.getenv("DEBUG", "true").lower() == "true"

    # Streamlit Configuration
    streamlit_port: int = int(os.getenv("STREAMLIT_PORT", "8501"))

    # Logging Configuration
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_file: str = os.getenv("LOG_FILE", "./logs/app.log")

    # MCP Server Configuration
    mcp_server_name: str = os.getenv("MCP_SERVER_NAME",
                                     "ecommerce-recommendation-mcp")
    mcp_server_version: str = os.getenv("MCP_SERVER_VERSION", "1.0.0")

    @property
    def postgres_url(self) -> str:
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    @property
    def elasticsearch_url(self) -> str:
        return f"http://{self.elasticsearch_host}:{self.elasticsearch_port}"

    class Config:
        env_file = ".env"


settings = Settings()