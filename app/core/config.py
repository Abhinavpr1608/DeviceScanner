import os
from pydantic import BaseModel

class Settings(BaseModel):
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./specula.db")
    NVD_API_KEY: str | None = os.getenv("NVD_API_KEY")

settings = Settings()
