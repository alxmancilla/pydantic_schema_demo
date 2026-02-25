"""
Configuration management for the FHIR demo application.
Loads settings from environment variables using python-dotenv.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""

    # MongoDB
    MONGODB_URI: str = os.getenv(
        "MONGODB_URI", "mongodb://localhost:27017"
    )
    MONGODB_DATABASE: str = os.getenv("MONGODB_DATABASE", "fhir_demo")

    # Application
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"

    @classmethod
    def get_mongodb_config(cls) -> dict:
        """Get MongoDB configuration dictionary."""
        return {
            "connection_string": cls.MONGODB_URI,
            "database_name": cls.MONGODB_DATABASE,
        }

    @classmethod
    def display_config(cls):
        """Display current configuration (excluding sensitive data)."""
        print("\n📋 Application Configuration:")
        print(f"  MongoDB URI: {cls.MONGODB_URI}")
        print(f"  Database: {cls.MONGODB_DATABASE}")
        print(f"  Log Level: {cls.LOG_LEVEL}")
        print(f"  Debug: {cls.DEBUG}")


# Create singleton instance
settings = Settings()
