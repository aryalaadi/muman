"""Music search functionality with fuzzy matching algorithms."""

import logging
from typing import List, Tuple
from fuzzywuzzy import fuzz, process
from src.database.models import Song
from src.database.manager import DatabaseManager
from config import SEARCH_THRESHOLD


class MusicSearcher:
    """Provides advanced search functionality for music files."""
    
    def __init__(self, db_manager: DatabaseManager):
        """Initialize the music searcher."""
        self.db_manager = db_manager
        self.logger = logging.getLogger(__name__)
    
    def search_songs(self, query: str, limit: int = 10) -> List[Tuple[Song, int]]:
        """
        Search for songs using fuzzy matching algorithms.
        
        Args:
            query: Search query string.
            limit: Maximum number of results to return.
            
        Returns:
            List of tuples containing (Song, score) sorted by relevance.
        """
        all_songs = self.db_manager.get_all_songs()
        if not all_songs:
            return []
        
        # Create searchable strings for each song
        song_strings = []
        for song in all_songs:
            # Combine title, artist, and album for comprehensive search
            search_string = f"{song.title} {song.artist} {song.album}".lower()
            song_strings.append(search_string)
        
        # Use fuzzy matching to find best matches
        matches = process.extract(
            query.lower(), 
            song_strings, 
            scorer=fuzz.partial_ratio,
            limit=limit
        )
        
        # Filter by threshold and return with song objects
        results = []
        for match_string, score in matches:
            if score >= SEARCH_THRESHOLD:
                # Find the corresponding song
                index = song_strings.index(match_string)
                results.append((all_songs[index], score))
        
        return results
    
    def search_by_title(self, title: str, limit: int = 10) -> List[Tuple[Song, int]]:
        """
        Search songs specifically by title.
        
        Args:
            title: Title to search for.
            limit: Maximum number of results to return.
            
        Returns:
            List of tuples containing (Song, score) sorted by relevance.
        """
        all_songs = self.db_manager.get_all_songs()
        if not all_songs:
            return []
        
        song_titles = [song.title.lower() for song in all_songs]
        matches = process.extract(
            title.lower(),
            song_titles,
            scorer=fuzz.ratio,
            limit=limit
        )
        
        results = []
        for match_title, score in matches:
            if score >= SEARCH_THRESHOLD:
                index = song_titles.index(match_title)
                results.append((all_songs[index], score))
        
        return results
    
    def search_by_artist(self, artist: str, limit: int = 10) -> List[Tuple[Song, int]]:
        """
        Search songs by artist name.
        
        Args:
            artist: Artist name to search for.
            limit: Maximum number of results to return.
            
        Returns:
            List of tuples containing (Song, score) sorted by relevance.
        """
        all_songs = self.db_manager.get_all_songs()
        if not all_songs:
            return []
        
        # Group songs by artist and use fuzzy matching on artist names
        artists = {}
        for song in all_songs:
            artist_lower = song.artist.lower()
            if artist_lower not in artists:
                artists[artist_lower] = []
            artists[artist_lower].append(song)
        
        artist_names = list(artists.keys())
        matches = process.extract(
            artist.lower(),
            artist_names,
            scorer=fuzz.ratio,
            limit=limit
        )
        
        results = []
        for match_artist, score in matches:
            if score >= SEARCH_THRESHOLD:
                songs_by_artist = artists[match_artist]
                for song in songs_by_artist:
                    results.append((song, score))
        
        return results[:limit]
    
    def search_by_album(self, album: str, limit: int = 10) -> List[Tuple[Song, int]]:
        """
        Search songs by album name.
        
        Args:
            album: Album name to search for.
            limit: Maximum number of results to return.
            
        Returns:
            List of tuples containing (Song, score) sorted by relevance.
        """
        all_songs = self.db_manager.get_all_songs()
        if not all_songs:
            return []
        
        # Group songs by album
        albums = {}
        for song in all_songs:
            album_lower = song.album.lower()
            if album_lower not in albums:
                albums[album_lower] = []
            albums[album_lower].append(song)
        
        album_names = list(albums.keys())
        matches = process.extract(
            album.lower(),
            album_names,
            scorer=fuzz.ratio,
            limit=limit
        )
        
        results = []
        for match_album, score in matches:
            if score >= SEARCH_THRESHOLD:
                songs_by_album = albums[match_album]
                for song in songs_by_album:
                    results.append((song, score))
        
        return results[:limit]
    
    def advanced_search(self, title: str = None, artist: str = None, album: str = None, limit: int = 10) -> List[Tuple[Song, int]]:
        """
        Perform advanced search with multiple criteria.
        
        Args:
            title: Title to search for (optional).
            artist: Artist to search for (optional).
            album: Album to search for (optional).
            limit: Maximum number of results to return.
            
        Returns:
            List of tuples containing (Song, score) sorted by relevance.
        """
        all_songs = self.db_manager.get_all_songs()
        if not all_songs:
            return []
        
        results = []
        for song in all_songs:
            total_score = 0
            criteria_count = 0
            
            if title:
                title_score = fuzz.partial_ratio(title.lower(), song.title.lower())
                total_score += title_score
                criteria_count += 1
            
            if artist:
                artist_score = fuzz.partial_ratio(artist.lower(), song.artist.lower())
                total_score += artist_score
                criteria_count += 1
            
            if album:
                album_score = fuzz.partial_ratio(album.lower(), song.album.lower())
                total_score += album_score
                criteria_count += 1
            
            if criteria_count > 0:
                average_score = total_score / criteria_count
                if average_score >= SEARCH_THRESHOLD:
                    results.append((song, int(average_score)))
        
        # Sort by score (descending) and return top results
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]
    
    def get_suggestions(self, partial_query: str, limit: int = 5) -> List[str]:
        """
        Get search suggestions based on partial input.
        
        Args:
            partial_query: Partial search query.
            limit: Maximum number of suggestions to return.
            
        Returns:
            List of suggested search terms.
        """
        all_songs = self.db_manager.get_all_songs()
        if not all_songs:
            return []
        
        # Collect unique titles, artists, and albums
        terms = set()
        for song in all_songs:
            terms.add(song.title.lower())
            terms.add(song.artist.lower())
            terms.add(song.album.lower())
        
        # Find best matching terms
        suggestions = process.extract(
            partial_query.lower(),
            list(terms),
            scorer=fuzz.partial_ratio,
            limit=limit
        )
        
        return [suggestion[0] for suggestion in suggestions if suggestion[1] >= 50]
