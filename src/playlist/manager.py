"""Playlist management functionality."""

import logging
from typing import List, Optional
from src.database.models import Song, Playlist
from src.database.manager import DatabaseManager
from src.music.search import MusicSearcher


class PlaylistManager:
    """Manages playlist operations including CRUD functionality."""
    
    def __init__(self, db_manager: DatabaseManager, searcher: MusicSearcher):
        """Initialize the playlist manager."""
        self.db_manager = db_manager
        self.searcher = searcher
        self.logger = logging.getLogger(__name__)
    
    def create_playlist(self, name: str, description: str = "") -> Optional[int]:
        """
        Create a new playlist.
        
        Args:
            name: Name of the playlist.
            description: Description of the playlist.
            
        Returns:
            Playlist ID if created successfully, None otherwise.
        """
        try:
            # Check if playlist with same name already exists
            existing = self.db_manager.get_playlist_by_name(name)
            if existing:
                self.logger.error(f"Playlist '{name}' already exists")
                return None
            
            playlist_id = self.db_manager.create_playlist(name, description)
            self.logger.info(f"Created playlist: {name} (ID: {playlist_id})")
            return playlist_id
        except Exception as e:
            self.logger.error(f"Error creating playlist '{name}': {e}")
            return None
    
    def get_playlist(self, identifier) -> Optional[Playlist]:
        """
        Get a playlist by ID or name.
        
        Args:
            identifier: Playlist ID (int) or name (str).
            
        Returns:
            Playlist object if found, None otherwise.
        """
        try:
            if isinstance(identifier, int):
                return self.db_manager.get_playlist_by_id(identifier)
            else:
                return self.db_manager.get_playlist_by_name(str(identifier))
        except Exception as e:
            self.logger.error(f"Error getting playlist '{identifier}': {e}")
            return None
    
    def get_all_playlists(self) -> List[Playlist]:
        """
        Get all playlists.
        
        Returns:
            List of all playlists.
        """
        try:
            return self.db_manager.get_all_playlists()
        except Exception as e:
            self.logger.error(f"Error getting all playlists: {e}")
            return []
    
    def update_playlist(self, identifier, name: str = None, description: str = None) -> bool:
        """
        Update a playlist's information.
        
        Args:
            identifier: Playlist ID (int) or name (str).
            name: New name for the playlist.
            description: New description for the playlist.
            
        Returns:
            True if updated successfully, False otherwise.
        """
        try:
            playlist = self.get_playlist(identifier)
            if not playlist:
                self.logger.error(f"Playlist '{identifier}' not found")
                return False
            
            # Check if new name conflicts with existing playlist
            if name and name != playlist.name:
                existing = self.db_manager.get_playlist_by_name(name)
                if existing and existing.id != playlist.id:
                    self.logger.error(f"Playlist '{name}' already exists")
                    return False
            
            self.db_manager.update_playlist(playlist.id, name, description)
            self.logger.info(f"Updated playlist: {playlist.name}")
            return True
        except Exception as e:
            self.logger.error(f"Error updating playlist '{identifier}': {e}")
            return False
    
    def delete_playlist(self, identifier) -> bool:
        """
        Delete a playlist.
        
        Args:
            identifier: Playlist ID (int) or name (str).
            
        Returns:
            True if deleted successfully, False otherwise.
        """
        try:
            playlist = self.get_playlist(identifier)
            if not playlist:
                self.logger.error(f"Playlist '{identifier}' not found")
                return False
            
            self.db_manager.delete_playlist(playlist.id)
            self.logger.info(f"Deleted playlist: {playlist.name}")
            return True
        except Exception as e:
            self.logger.error(f"Error deleting playlist '{identifier}': {e}")
            return False
    
    def add_song_to_playlist(self, playlist_identifier, song_identifier, position: int = None) -> bool:
        """
        Add a song to a playlist.
        
        Args:
            playlist_identifier: Playlist ID (int) or name (str).
            song_identifier: Song ID (int) or search query (str).
            position: Position in playlist (optional).
            
        Returns:
            True if song added successfully, False otherwise.
        """
        try:
            # Get playlist
            playlist = self.get_playlist(playlist_identifier)
            if not playlist:
                self.logger.error(f"Playlist '{playlist_identifier}' not found")
                return False
            
            # Get song
            song = self._resolve_song(song_identifier)
            if not song:
                self.logger.error(f"Song '{song_identifier}' not found")
                return False
            
            self.db_manager.add_song_to_playlist(playlist.id, song.id, position)
            self.logger.info(f"Added '{song.title}' to playlist '{playlist.name}'")
            return True
        except Exception as e:
            self.logger.error(f"Error adding song to playlist: {e}")
            return False
    
    def remove_song_from_playlist(self, playlist_identifier, song_identifier) -> bool:
        """
        Remove a song from a playlist.
        
        Args:
            playlist_identifier: Playlist ID (int) or name (str).
            song_identifier: Song ID (int) or search query (str).
            
        Returns:
            True if song removed successfully, False otherwise.
        """
        try:
            # Get playlist
            playlist = self.get_playlist(playlist_identifier)
            if not playlist:
                self.logger.error(f"Playlist '{playlist_identifier}' not found")
                return False
            
            # Get song
            song = self._resolve_song(song_identifier)
            if not song:
                self.logger.error(f"Song '{song_identifier}' not found")
                return False
            
            self.db_manager.remove_song_from_playlist(playlist.id, song.id)
            self.logger.info(f"Removed '{song.title}' from playlist '{playlist.name}'")
            return True
        except Exception as e:
            self.logger.error(f"Error removing song from playlist: {e}")
            return False
    
    def get_playlist_songs(self, playlist_identifier) -> List[Song]:
        """
        Get all songs in a playlist.
        
        Args:
            playlist_identifier: Playlist ID (int) or name (str).
            
        Returns:
            List of songs in the playlist.
        """
        try:
            playlist = self.get_playlist(playlist_identifier)
            if not playlist:
                self.logger.error(f"Playlist '{playlist_identifier}' not found")
                return []
            
            return self.db_manager.get_playlist_songs(playlist.id)
        except Exception as e:
            self.logger.error(f"Error getting playlist songs: {e}")
            return []
    
    def get_playlist_info(self, playlist_identifier) -> dict:
        """
        Get detailed information about a playlist.
        
        Args:
            playlist_identifier: Playlist ID (int) or name (str).
            
        Returns:
            Dictionary with playlist information.
        """
        try:
            playlist = self.get_playlist(playlist_identifier)
            if not playlist:
                return {}
            
            songs = self.get_playlist_songs(playlist_identifier)
            total_duration = sum(song.duration for song in songs)
            
            return {
                'id': playlist.id,
                'name': playlist.name,
                'description': playlist.description,
                'created_at': playlist.created_at,
                'updated_at': playlist.updated_at,
                'song_count': len(songs),
                'total_duration': total_duration,
                'songs': songs
            }
        except Exception as e:
            self.logger.error(f"Error getting playlist info: {e}")
            return {}
    
    def search_songs_for_playlist(self, query: str, limit: int = 10) -> List[Song]:
        """
        Search for songs to add to a playlist.
        
        Args:
            query: Search query.
            limit: Maximum number of results.
            
        Returns:
            List of matching songs.
        """
        try:
            results = self.searcher.search_songs(query, limit)
            return [song for song, score in results]
        except Exception as e:
            self.logger.error(f"Error searching songs: {e}")
            return []
    
    def _resolve_song(self, song_identifier) -> Optional[Song]:
        """
        Resolve a song identifier to a Song object.
        
        Args:
            song_identifier: Song ID (int) or search query (str).
            
        Returns:
            Song object if found, None otherwise.
        """
        if isinstance(song_identifier, int):
            return self.db_manager.get_song_by_id(song_identifier)
        else:
            # Search for song by query
            results = self.searcher.search_songs(str(song_identifier), limit=1)
            if results:
                return results[0][0]  # Return the first (best) match
            return None
    
    def duplicate_playlist(self, source_identifier, new_name: str, description: str = "") -> Optional[int]:
        """
        Create a copy of an existing playlist.
        
        Args:
            source_identifier: Source playlist ID (int) or name (str).
            new_name: Name for the new playlist.
            description: Description for the new playlist.
            
        Returns:
            New playlist ID if created successfully, None otherwise.
        """
        try:
            # Get source playlist
            source_playlist = self.get_playlist(source_identifier)
            if not source_playlist:
                self.logger.error(f"Source playlist '{source_identifier}' not found")
                return None
            
            # Create new playlist
            new_playlist_id = self.create_playlist(new_name, description)
            if not new_playlist_id:
                return None
            
            # Copy songs from source to new playlist
            source_songs = self.get_playlist_songs(source_identifier)
            for i, song in enumerate(source_songs, 1):
                self.db_manager.add_song_to_playlist(new_playlist_id, song.id, i)
            
            self.logger.info(f"Duplicated playlist '{source_playlist.name}' as '{new_name}'")
            return new_playlist_id
        except Exception as e:
            self.logger.error(f"Error duplicating playlist: {e}")
            return None
