"""Ollama client for music recommendations and chat functionality."""

import json
import logging
import requests
from typing import Optional, Dict, Any
from config import OLLAMA_URL, OLLAMA_MODEL


class OllamaClient:
    """Client for interacting with Ollama for music recommendations."""
    
    def __init__(self):
        """Initialize the Ollama client."""
        self.base_url = OLLAMA_URL
        self.model = OLLAMA_MODEL
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.timeout = 30
    
    def is_available(self) -> bool:
        """
        Check if Ollama is available and the model is loaded.
        
        Returns:
            True if Ollama is available, False otherwise.
        """
        try:
            response = self.session.get(f"{self.base_url}/api/tags")
            if response.status_code == 200:
                models = response.json().get('models', [])
                return any(model.get('name', '').startswith(self.model.split(':')[0]) for model in models)
            return False
        except Exception as e:
            self.logger.error(f"Error checking Ollama availability: {e}")
            return False
    
    def chat(self, message: str, context: str = None) -> Optional[str]:
        """
        Send a chat message to Ollama and get a response.
        
        Args:
            message: User message to send.
            context: Optional context about user's music library.
            
        Returns:
            Ollama's response as a string, or None if error occurred.
        """
        try:
            # Prepare the prompt with music context
            system_prompt = self._get_system_prompt()
            full_prompt = f"{system_prompt}\n\n"
            
            if context:
                full_prompt += f"Music Library Context:\n{context}\n\n"
            
            full_prompt += f"User: {message}\nAssistant:"
            
            payload = {
                "model": self.model,
                "prompt": full_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "max_tokens": 500
                }
            }
            
            response = self.session.post(
                f"{self.base_url}/api/generate",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', '').strip()
            else:
                self.logger.error(f"Ollama API error: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error communicating with Ollama: {e}")
            return None
    
    def get_music_recommendations(self, user_preferences: Dict[str, Any]) -> Optional[str]:
        """
        Get music recommendations based on user preferences.
        
        Args:
            user_preferences: Dictionary containing user's music preferences.
            
        Returns:
            Recommendation text or None if error occurred.
        """
        try:
            # Build context from user preferences
            context_parts = []
            
            if 'favorite_artists' in user_preferences:
                context_parts.append(f"Favorite artists: {', '.join(user_preferences['favorite_artists'])}")
            
            if 'favorite_genres' in user_preferences:
                context_parts.append(f"Favorite genres: {', '.join(user_preferences['favorite_genres'])}")
            
            if 'recent_songs' in user_preferences:
                recent = [f"{song['title']} by {song['artist']}" for song in user_preferences['recent_songs'][:5]]
                context_parts.append(f"Recently played: {', '.join(recent)}")
            
            if 'mood' in user_preferences:
                context_parts.append(f"Current mood: {user_preferences['mood']}")
            
            context = "\n".join(context_parts) if context_parts else "No specific preferences provided"
            
            message = "Based on my music preferences, can you recommend some songs or artists I might enjoy?"
            
            return self.chat(message, context)
            
        except Exception as e:
            self.logger.error(f"Error getting music recommendations: {e}")
            return None
    
    def analyze_playlist(self, playlist_info: Dict[str, Any]) -> Optional[str]:
        """
        Analyze a playlist and provide insights.
        
        Args:
            playlist_info: Dictionary containing playlist information.
            
        Returns:
            Analysis text or None if error occurred.
        """
        try:
            songs = playlist_info.get('songs', [])
            if not songs:
                return "This playlist is empty. Add some songs to get analysis!"
            
            # Build context about the playlist
            context_parts = [
                f"Playlist: {playlist_info.get('name', 'Unknown')}",
                f"Total songs: {len(songs)}",
                f"Total duration: {self._format_duration(playlist_info.get('total_duration', 0))}"
            ]
            
            # Add sample songs
            sample_songs = songs[:10]  # First 10 songs
            song_list = [f"{song.title} by {song.artist}" for song in sample_songs]
            context_parts.append(f"Songs include: {', '.join(song_list)}")
            
            if len(songs) > 10:
                context_parts.append(f"... and {len(songs) - 10} more songs")
            
            context = "\n".join(context_parts)
            message = "Can you analyze this playlist and tell me about its musical style, mood, and suggest similar music?"
            
            return self.chat(message, context)
            
        except Exception as e:
            self.logger.error(f"Error analyzing playlist: {e}")
            return None
    
    def suggest_playlist_name(self, songs: list) -> Optional[str]:
        """
        Suggest a name for a playlist based on its songs.
        
        Args:
            songs: List of Song objects.
            
        Returns:
            Suggested playlist name or None if error occurred.
        """
        try:
            if not songs:
                return None
            
            # Build context with song information
            song_list = [f"{song.title} by {song.artist}" for song in songs[:10]]
            context = f"Songs in playlist: {', '.join(song_list)}"
            
            if len(songs) > 10:
                context += f" (and {len(songs) - 10} more songs)"
            
            message = "Based on these songs, suggest a creative and fitting name for this playlist. Just provide the name, no explanation."
            
            response = self.chat(message, context)
            if response:
                # Clean up the response to get just the name
                lines = response.strip().split('\n')
                return lines[0].strip('"').strip("'").strip()
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error suggesting playlist name: {e}")
            return None
    
    def _get_system_prompt(self) -> str:
        """
        Get the system prompt for music-related conversations.
        
        Returns:
            System prompt string.
        """
        return """You are a knowledgeable music assistant that helps users with music recommendations, playlist analysis, and music-related questions. You have extensive knowledge of various genres, artists, albums, and songs across different time periods and cultures.

Guidelines:
- Provide helpful and accurate music recommendations
- Consider the user's preferences and context when making suggestions
- Be conversational and friendly
- Focus on music-related topics
- If asked about non-music topics, politely redirect to music
- Keep responses concise but informative
- Use specific artist and song names when possible"""
    
    def _format_duration(self, seconds: int) -> str:
        """
        Format duration in seconds to human-readable format.
        
        Args:
            seconds: Duration in seconds.
            
        Returns:
            Formatted duration string.
        """
        if seconds < 60:
            return f"{seconds} seconds"
        elif seconds < 3600:
            minutes = seconds // 60
            remaining_seconds = seconds % 60
            return f"{minutes}:{remaining_seconds:02d}"
        else:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            return f"{hours}:{minutes:02d}:00"
    
    def test_connection(self) -> Dict[str, Any]:
        """
        Test the connection to Ollama and return status information.
        
        Returns:
            Dictionary with connection status and available models.
        """
        try:
            # Test basic connection
            response = self.session.get(f"{self.base_url}/api/tags")
            
            if response.status_code == 200:
                data = response.json()
                models = data.get('models', [])
                model_names = [model.get('name', '') for model in models]
                
                return {
                    'connected': True,
                    'models_available': model_names,
                    'target_model': self.model,
                    'target_model_available': any(name.startswith(self.model.split(':')[0]) for name in model_names)
                }
            else:
                return {
                    'connected': False,
                    'error': f"HTTP {response.status_code}: {response.text}",
                    'models_available': [],
                    'target_model': self.model,
                    'target_model_available': False
                }
                
        except Exception as e:
            return {
                'connected': False,
                'error': str(e),
                'models_available': [],
                'target_model': self.model,
                'target_model_available': False
            }
