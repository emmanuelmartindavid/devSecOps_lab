from dataclasses import dataclass
from os import getenv


@dataclass(frozen=True)
class Settings:
    app_name: str = "SecureOps"
    environment: str = "development"
    database_url: str = "sqlite:///./secureops.db"

    jwt_secret: str = ""
    webhook_secret: str = ""

    @classmethod
    def from_env(cls) -> "Settings":
        environment = getenv("SECUREOPS_ENV", "development")
        if environment not in {"development", "test", "production"}:
            raise ValueError("Invalid SECUREOPS_ENV")
        return cls(environment=environment, database_url=getenv("DATABASE_URL", "sqlite:///./secureops.db"), jwt_secret=getenv("SECUREOPS_JWT_SECRET", ""), webhook_secret=getenv("SECUREOPS_WEBHOOK_SECRET", ""))
