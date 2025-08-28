"""Music player functionality using pygame."""

import pygame
import threading
import time
import logging
from typing import List, Optional
from src.database.models import Song


class MusicPlayer:
    """Simple music player using pygame for audio playback."""
    
    def __init__(self):
        """Initialize the music player."""
        pygame.mixer.init()
        self.current_song: Optional[Song] = None
        self.playlist: List[Song] = []
        self.current_index: int = 0
        self.is_playing: bool = False
        self.is_paused: bool = False
        self.volume: float = 0.7
        self.position: float = 0.0
        self.logger = logging.getLogger(__name__)
        
        # Set initial volume
        pygame.mixer.music.set_volume(self.volume)
    
    def load_song(self, song: Song) -> bool:
        """
        Load a song for playback.
        
        Args:
            song: Song object to load.
            
        Returns:
            True if song loaded successfully, False otherwise.
        """
        try:
            pygame.mixer.music.load(song.file_path)
            self.current_song = song
            self.logger.info(f"Loaded song: {song.title} by {song.artist}")
            return True
        except pygame.error as e:
            self.logger.error(f"Error loading song {song.file_path}: {e}")
            return False
    
    def play(self) -> bool:
        """
        Start playing the currently loaded song.
        
        Returns:
            True if playback started successfully, False otherwise.
        """
        try:
            if self.is_paused:
                pygame.mixer.music.unpause()
                self.is_paused = False
            else:
                pygame.mixer.music.play()
            
            self.is_playing = True
            if self.current_song:
                self.logger.info(f"Playing: {self.current_song.title} by {self.current_song.artist}")
            return True
        except pygame.error as e:
            self.logger.error(f"Error starting playback: {e}")
            return False
    
    def pause(self):
        """Pause the current playback."""
        if self.is_playing and not self.is_paused:
            pygame.mixer.music.pause()
            self.is_paused = True
            self.logger.info("Playback paused")
    
    def stop(self):
        """Stop the current playback."""
        pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False
        self.position = 0.0
        self.logger.info("Playback stopped")
    
    def set_volume(self, volume: float):
        """
        Set the playback volume.
        
        Args:
            volume: Volume level (0.0 to 1.0).
        """
        self.volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(self.volume)
        self.logger.info(f"Volume set to {self.volume:.1%}")
    
    def get_volume(self) -> float:
        """Get the current volume level."""
        return self.volume
    
    def is_song_playing(self) -> bool:
        """Check if a song is currently playing."""
        return pygame.mixer.music.get_busy() and self.is_playing and not self.is_paused
    
    def load_playlist(self, songs: List[Song], start_index: int = 0):
        """
        Load a playlist of songs.
        
        Args:
            songs: List of songs to load.
            start_index: Index of the song to start with.
        """
        self.playlist = songs
        self.current_index = max(0, min(start_index, len(songs) - 1))
        if songs:
            self.logger.info(f"Loaded playlist with {len(songs)} songs")
    
    def play_playlist(self, songs: List[Song], start_index: int = 0) -> bool:
        """
        Play a playlist of songs.
        
        Args:
            songs: List of songs to play.
            start_index: Index of the song to start with.
            
        Returns:
            True if playlist started successfully, False otherwise.
        """
        if not songs:
            self.logger.warning("Cannot play empty playlist")
            return False
        
        self.load_playlist(songs, start_index)
        return self.play_current_song()
    
    def play_current_song(self) -> bool:
        """
        Play the current song in the playlist.
        
        Returns:
            True if song started successfully, False otherwise.
        """
        if not self.playlist or self.current_index >= len(self.playlist):
            return False
        
        current_song = self.playlist[self.current_index]
        if self.load_song(current_song):
            return self.play()
        return False
    
    def next_song(self) -> bool:
        """
        Skip to the next song in the playlist.
        
        Returns:
            True if next song started successfully, False otherwise.
        """
        if not self.playlist:
            return False
        
        self.current_index = (self.current_index + 1) % len(self.playlist)
        self.stop()
        return self.play_current_song()
    
    def previous_song(self) -> bool:
        """
        Go to the previous song in the playlist.
        
        Returns:
            True if previous song started successfully, False otherwise.
        """
        if not self.playlist:
            return False
        
        self.current_index = (self.current_index - 1) % len(self.playlist)
        self.stop()
        return self.play_current_song()
    
    def get_current_song(self) -> Optional[Song]:
        """Get the currently loaded song."""
        return self.current_song
    
    def get_playlist_info(self) -> dict:
        """
        Get information about the current playlist.
        
        Returns:
            Dictionary with playlist information.
        """
        return {
            'total_songs': len(self.playlist),
            'current_index': self.current_index,
            'current_song': self.current_song.title if self.current_song else None,
            'is_playing': self.is_song_playing(),
            'is_paused': self.is_paused,
            'volume': self.volume
        }
    
    def cleanup(self):
        """Clean up pygame resources."""
        try:
            pygame.mixer.quit()
        except:
            pass
