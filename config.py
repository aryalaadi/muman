import os

# Database configuration
DATABASE_PATH = os.path.expanduser("~/.music_manager.db")

# Music directory configuration
MUSIC_DIRECTORY = os.path.expanduser("~/data/music")

# Supported audio formats
SUPPORTED_FORMATS = ['.mp3', '.wav', '.flac', '.ogg', '.m4a', '.aac']

# Ollama configuration
OLLAMA_URL = "http://localhost:11434"
OLLAMA_MODEL = "qwen3:0.6b"

# Search configuration
SEARCH_THRESHOLD = 60  # Fuzzy matching threshold (0-100)
