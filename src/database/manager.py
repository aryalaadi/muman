"""Database manager for the music playlist manager."""

import sqlite3
import os
from typing import List, Optional
from datetime import datetime
from .models import Song, Playlist, PlaylistSong
from config import DATABASE_PATH


class DatabaseManager:
    """Manages database operations for the music playlist manager."""
    
    def __init__(self):
        """Initialize the database manager and create tables if they don't exist."""
        self.db_path = DATABASE_PATH
        self._create_tables()
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection."""
        return sqlite3.connect(self.db_path)
    
    def _create_tables(self):
        """Create database tables if they don't exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Create songs table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS songs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    artist TEXT,
                    album TEXT,
                    file_path TEXT UNIQUE NOT NULL,
                    duration INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create playlists table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS playlists (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create playlist_songs table (many-to-many relationship)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS playlist_songs (
                    playlist_id INTEGER,
                    song_id INTEGER,
                    position INTEGER,
                    FOREIGN KEY (playlist_id) REFERENCES playlists (id) ON DELETE CASCADE,
                    FOREIGN KEY (song_id) REFERENCES songs (id) ON DELETE CASCADE,
                    PRIMARY KEY (playlist_id, song_id)
                )
            """)
            
            conn.commit()
    
    # Song operations
    def add_song(self, song: Song) -> int:
        """Add a song to the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO songs (title, artist, album, file_path, duration)
                VALUES (?, ?, ?, ?, ?)
            """, (song.title, song.artist, song.album, song.file_path, song.duration))
            conn.commit()
            return cursor.lastrowid
    
    def get_song_by_id(self, song_id: int) -> Optional[Song]:
        """Get a song by its ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM songs WHERE id = ?", (song_id,))
            row = cursor.fetchone()
            if row:
                return Song(*row)
            return None
    
    def search_songs(self, query: str) -> List[Song]:
        """Search for songs by title, artist, or album."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            search_pattern = f"%{query}%"
            cursor.execute("""
                SELECT * FROM songs 
                WHERE title LIKE ? OR artist LIKE ? OR album LIKE ?
                ORDER BY title
            """, (search_pattern, search_pattern, search_pattern))
            rows = cursor.fetchall()
            return [Song(*row) for row in rows]
    
    def get_all_songs(self) -> List[Song]:
        """Get all songs from the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM songs ORDER BY title")
            rows = cursor.fetchall()
            return [Song(*row) for row in rows]
    
    # Playlist operations
    def create_playlist(self, name: str, description: str = "") -> int:
        """Create a new playlist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO playlists (name, description)
                VALUES (?, ?)
            """, (name, description))
            conn.commit()
            return cursor.lastrowid
    
    def get_playlist_by_id(self, playlist_id: int) -> Optional[Playlist]:
        """Get a playlist by its ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM playlists WHERE id = ?", (playlist_id,))
            row = cursor.fetchone()
            if row:
                return Playlist(*row)
            return None
    
    def get_playlist_by_name(self, name: str) -> Optional[Playlist]:
        """Get a playlist by its name."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM playlists WHERE name = ?", (name,))
            row = cursor.fetchone()
            if row:
                return Playlist(*row)
            return None
    
    def get_all_playlists(self) -> List[Playlist]:
        """Get all playlists from the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM playlists ORDER BY name")
            rows = cursor.fetchall()
            return [Playlist(*row) for row in rows]
    
    def update_playlist(self, playlist_id: int, name: str = None, description: str = None):
        """Update a playlist's information."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            updates = []
            params = []
            
            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if description is not None:
                updates.append("description = ?")
                params.append(description)
            
            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(playlist_id)
                query = f"UPDATE playlists SET {', '.join(updates)} WHERE id = ?"
                cursor.execute(query, params)
                conn.commit()
    
    def delete_playlist(self, playlist_id: int):
        """Delete a playlist and all its associations."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM playlist_songs WHERE playlist_id = ?", (playlist_id,))
            cursor.execute("DELETE FROM playlists WHERE id = ?", (playlist_id,))
            conn.commit()
    
    # Playlist-Song operations
    def add_song_to_playlist(self, playlist_id: int, song_id: int, position: int = None):
        """Add a song to a playlist."""
        if position is None:
            position = self.get_playlist_song_count(playlist_id) + 1
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO playlist_songs (playlist_id, song_id, position)
                VALUES (?, ?, ?)
            """, (playlist_id, song_id, position))
            
            # Update playlist updated_at
            cursor.execute("""
                UPDATE playlists SET updated_at = CURRENT_TIMESTAMP WHERE id = ?
            """, (playlist_id,))
            conn.commit()
    
    def remove_song_from_playlist(self, playlist_id: int, song_id: int):
        """Remove a song from a playlist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM playlist_songs WHERE playlist_id = ? AND song_id = ?
            """, (playlist_id, song_id))
            
            # Update playlist updated_at
            cursor.execute("""
                UPDATE playlists SET updated_at = CURRENT_TIMESTAMP WHERE id = ?
            """, (playlist_id,))
            conn.commit()
    
    def get_playlist_songs(self, playlist_id: int) -> List[Song]:
        """Get all songs in a playlist ordered by position."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT s.* FROM songs s
                JOIN playlist_songs ps ON s.id = ps.song_id
                WHERE ps.playlist_id = ?
                ORDER BY ps.position
            """, (playlist_id,))
            rows = cursor.fetchall()
            return [Song(*row) for row in rows]
    
    def get_playlist_song_count(self, playlist_id: int) -> int:
        """Get the number of songs in a playlist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) FROM playlist_songs WHERE playlist_id = ?
            """, (playlist_id,))
            return cursor.fetchone()[0]
