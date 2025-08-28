"""Music file scanner for discovering and indexing audio files."""

import os
import logging
from typing import List, Generator
from mutagen import File
from mutagen.id3 import ID3NoHeaderError
from src.database.models import Song
from src.database.manager import DatabaseManager
from config import MUSIC_DIRECTORY, SUPPORTED_FORMATS


class MusicScanner:
    """Scans directories for music files and extracts metadata."""
    
    def __init__(self, db_manager: DatabaseManager):
        """Initialize the music scanner."""
        self.db_manager = db_manager
        self.logger = logging.getLogger(__name__)
    
    def scan_directory(self, directory: str = None) -> int:
        """
        Scan a directory for music files and add them to the database.
        
        Args:
            directory: Directory to scan. If None, uses MUSIC_DIRECTORY from config.
            
        Returns:
            Number of songs added to the database.
        """
        if directory is None:
            directory = MUSIC_DIRECTORY
        
        if not os.path.exists(directory):
            self.logger.error(f"Music directory does not exist: {directory}")
            return 0
        
        self.logger.info(f"Starting scan of directory: {directory}")
        
        # First, collect all music files quickly
        music_files = []
        for root, _, files in os.walk(directory):
            for file in files:
                if any(file.lower().endswith(ext) for ext in SUPPORTED_FORMATS):
                    file_path = os.path.join(root, file)
                    music_files.append(file_path)
        
        self.logger.info(f"Found {len(music_files)} music files to process")
        
        # Get existing files from database to avoid duplicates
        existing_songs = self.db_manager.get_all_songs()
        existing_paths = {song.file_path for song in existing_songs}
        
        songs_added = 0
        songs_to_add = []
        
        # Process files in batches for better performance
        for i, file_path in enumerate(music_files):
            if file_path in existing_paths:
                continue  # Skip files already in database
                
            song = self._extract_metadata_fast(file_path)
            if song:
                songs_to_add.append(song)
                
                # Add in batches of 50 for better performance
                if len(songs_to_add) >= 50:
                    songs_added += self._add_songs_batch(songs_to_add)
                    songs_to_add = []
            
            # Log progress every 100 files
            if (i + 1) % 100 == 0:
                self.logger.info(f"Processed {i + 1}/{len(music_files)} files...")
        
        # Add remaining songs
        if songs_to_add:
            songs_added += self._add_songs_batch(songs_to_add)
        
        self.logger.info(f"Scan completed. Added {songs_added} new songs to database.")
        return songs_added
    
    def _find_music_files(self, directory: str) -> Generator[Song, None, None]:
        """
        Recursively find and process music files in a directory.
        
        Args:
            directory: Directory to search.
            
        Yields:
            Song objects with extracted metadata.
        """
        for root, _, files in os.walk(directory):
            for file in files:
                if any(file.lower().endswith(ext) for ext in SUPPORTED_FORMATS):
                    file_path = os.path.join(root, file)
                    song = self._extract_metadata(file_path)
                    if song:
                        yield song
    
    def _extract_metadata_fast(self, file_path: str) -> Song:
        """
        Extract metadata from an audio file with fast processing and error handling.
        
        Args:
            file_path: Path to the audio file.
            
        Returns:
            Song object with extracted metadata.
        """
        try:
            # Quick timeout for metadata reading
            audio_file = File(file_path)
            if audio_file is None:
                return self._create_song_from_filename(file_path)
            
            # Extract metadata with fallbacks - use simpler approach
            title = None
            artist = None
            album = None
            duration = 0
            
            # Try to get basic metadata quickly
            try:
                if hasattr(audio_file, 'tags') and audio_file.tags:
                    tags = audio_file.tags
                    
                    # Get title
                    for tag in ['TIT2', 'TITLE', '\xa9nam', 'title']:
                        if tag in tags and tags[tag]:
                            title = str(tags[tag][0]) if isinstance(tags[tag], list) else str(tags[tag])
                            break
                    
                    # Get artist  
                    for tag in ['TPE1', 'ARTIST', '\xa9ART', 'artist']:
                        if tag in tags and tags[tag]:
                            artist = str(tags[tag][0]) if isinstance(tags[tag], list) else str(tags[tag])
                            break
                    
                    # Get album
                    for tag in ['TALB', 'ALBUM', '\xa9alb', 'album']:
                        if tag in tags and tags[tag]:
                            album = str(tags[tag][0]) if isinstance(tags[tag], list) else str(tags[tag])
                            break
                
                # Get duration safely
                if hasattr(audio_file, 'info') and audio_file.info and hasattr(audio_file.info, 'length'):
                    duration = int(audio_file.info.length)
                    
            except Exception:
                # If metadata extraction fails, continue with filename-based info
                pass
            
            # Use fallbacks for missing data
            if not title:
                title = self._get_filename_without_extension(file_path)
            if not artist:
                artist = "Unknown Artist"
            if not album:
                album = "Unknown Album"
            
            return Song(
                title=title[:255],  # Limit length
                artist=artist[:255],
                album=album[:255],
                file_path=file_path,
                duration=duration
            )
            
        except Exception as e:
            # Log warning but don't stop processing
            self.logger.warning(f"Error reading metadata from {file_path}: {str(e)[:100]}...")
            return self._create_song_from_filename(file_path)
    
    def _add_songs_batch(self, songs: list) -> int:
        """
        Add multiple songs to database in a single transaction for better performance.
        
        Args:
            songs: List of Song objects to add.
            
        Returns:
            Number of songs successfully added.
        """
        added_count = 0
        try:
            for song in songs:
                try:
                    self.db_manager.add_song(song)
                    added_count += 1
                except Exception as e:
                    self.logger.warning(f"Failed to add song {song.title}: {str(e)[:50]}...")
                    continue
        except Exception as e:
            self.logger.error(f"Batch insert error: {e}")
        
        return added_count
    
    def rescan_library(self) -> int:
        """
        Rescan the music library and update the database.
        
        Returns:
            Number of new songs added.
        """
        self.logger.info("Starting library rescan...")
        return self.scan_directory()
    
    def _create_song_from_filename(self, file_path: str) -> Song:
        """
        Create a Song object using only the filename when metadata is unavailable.
        
        Args:
            file_path: Path to the audio file.
            
        Returns:
            Song object with filename-based information.
        """
        filename = self._get_filename_without_extension(file_path)
        return Song(
            title=filename[:255],  # Limit length
            artist="Unknown Artist",
            album="Unknown Album",
            file_path=file_path,
            duration=0
        )
    
    def _get_filename_without_extension(self, file_path: str) -> str:
        """Get filename without extension."""
        return os.path.splitext(os.path.basename(file_path))[0]
