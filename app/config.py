from dataclasses import dataclass
from os import getenv


@dataclass(frozen=True)
class Settings:
    app_name: str = "SecureOps"
    environment: str = "development"

    @classmethod
    def from_env(cls) -> "Settings":
        environment = getenv("SECUREOPS_ENV", "development")
        if environment not in {"development", "test", "production"}:
            raise ValueError("Invalid SECUREOPS_ENV")
        return cls(environment=environment)
