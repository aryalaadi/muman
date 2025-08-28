#!/usr/bin/env python3
"""
Music Playlist Manager

A comprehensive CLI music playlist manager with the following features:
- Music scanning and indexing from ~/data/music
- SQLite database for playlist management
- CRUD operations for playlists
- Music playback functionality
- Smart search algorithms for finding songs
- Ollama integration for music recommendations

Usage:
    python main.py

Requirements:
    - Python 3.7+
    - pygame for audio playback
    - mutagen for audio metadata
    - rich for CLI interface
    - fuzzywuzzy for search
    - requests for Ollama communication
    - Ollama running locally with qwen3:0.6b model
"""

import sys
import os

# Add src directory to path so we can import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.cli import MusicCLI


def main():
    """Main entry point for the Music Playlist Manager."""
    try:
        cli = MusicCLI()
        cli.run()
    except KeyboardInterrupt:
        print("\n\nGoodbye! 🎵")
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
