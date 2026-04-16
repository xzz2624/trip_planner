import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv(r"D:\python_object\agent\trip_planner\config.env")

class Settings(BaseModel):
    openai_api_key: str = Field(default=os.getenv("OPENAI_API_KEY", ""))
    openai_model: str = Field(default=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"))
    openai_base_url: str = Field(default=os.getenv("OPENAI_BASE_URL", ""))
    llm_temperature: float = Field(default=float(os.getenv("LLM_TEMPERATURE", "0.2")))
    llm_timeout: int = Field(default=int(os.getenv("LLM_TIMEOUT", "60")))

    amap_api_key: str = Field(default=os.getenv("AMAP_API_KEY", ""))
    amap_base_url: str = Field(default=os.getenv("AMAP_BASE_URL", "https://restapi.amap.com"))

@lru_cache
def get_settings() -> Settings:
    return Settings()