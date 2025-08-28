"""Database models for the music playlist manager."""

import sqlite3
from typing import List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Song:
    """Represents a song in the database."""
    id: Optional[int] = None
    title: str = ""
    artist: str = ""
    album: str = ""
    file_path: str = ""
    duration: int = 0  # in seconds
    created_at: Optional[str] = None


@dataclass
class Playlist:
    """Represents a playlist in the database."""
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


@dataclass
class PlaylistSong:
    """Represents the many-to-many relationship between playlists and songs."""
    playlist_id: int
    song_id: int
    position: int
