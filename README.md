# 🎵 Music Playlist Manager

A comprehensive CLI music playlist manager built with Python that provides music scanning, playlist management, playback functionality, and AI-powered music recommendations.

## Features

- **🔍 Music Library Scanning**: Automatically scan `~/data/music` (or custom directories) for audio files
- **💾 Database Management**: SQLite database for persistent storage of songs and playlists
- **📝 Playlist CRUD Operations**: Create, read, update, and delete playlists
- **🎵 Music Playback**: Play individual songs or entire playlists
- **🔎 Smart Search**: Fuzzy search algorithms to find songs by title, artist, or album
- **🤖 AI Assistant**: Ollama integration with qwen3:0.6b for music recommendations and chat
- **🎨 Rich CLI Interface**: Beautiful command-line interface with tables and colors

## Requirements

### System Requirements
- Python 3.7 or higher
- Audio system with speakers/headphones

### Python Dependencies
- `sqlite3` (built-in)
- `pygame` - Audio playback
- `mutagen` - Audio metadata extraction
- `fuzzywuzzy[speedup]` - Fuzzy string matching
- `python-levenshtein` - String similarity
- `requests` - HTTP client for Ollama
- `rich` - Rich terminal interface
- `tabulate` - Table formatting
- `click` - Command line interface

### Optional Requirements
- **Ollama** with **qwen3:0.6b** model for AI features
  - Install from: https://ollama.ai
  - Run: `ollama pull qwen3:0.6b`

## Installation

1. **Clone or download this project**
   ```bash
   cd /path/to/your/workspace
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up your music directory**
   - Create `~/data/music` directory and add your music files
   - Or modify `config.py` to point to your music location

4. **Optional: Install Ollama for AI features**
   ```bash
   # Install Ollama (visit https://ollama.ai for instructions)
   curl -fsSL https://ollama.ai/install.sh | sh
   
   # Pull the qwen3:0.6b model
   ollama pull qwen3:0.6b
   
   # Start Ollama service
   ollama serve
   ```

## Usage

### Starting the Application
```bash
python main.py
```

### Main Menu Options

#### 1. Playlist Management
- **Create Playlist**: Create new playlists with name and description
- **List Playlists**: View all your playlists
- **View Playlist**: See songs in a specific playlist
- **Edit Playlist**: Update playlist name and description
- **Delete Playlist**: Remove a playlist permanently
- **Add Song to Playlist**: Search and add songs to playlists
- **Remove Song from Playlist**: Remove songs from playlists

#### 2. Music Search & Browse
- **Search All Songs**: General search across title, artist, and album
- **Search by Title**: Find songs by title
- **Search by Artist**: Find songs by specific artists
- **Search by Album**: Find songs from specific albums
- **Browse All Songs**: View your entire music library

#### 3. Music Player
- **Play Song**: Search and play individual songs
- **Play Playlist**: Play entire playlists
- **Pause/Resume**: Control playback
- **Stop**: Stop current playback
- **Next/Previous Song**: Navigate through playlist
- **Set Volume**: Adjust playback volume (0.0 to 1.0)
- **Player Status**: View current player information

#### 4. Library Management
- **Rescan Music Library**: Refresh your music database
- **Library Statistics**: View stats about your collection
- **Scan Custom Directory**: Add music from other folders

#### 5. Chat with AI Assistant
- **Music Recommendations**: Get personalized suggestions
- **Playlist Analysis**: AI analysis of your playlists
- **Music Chat**: Ask questions about music, genres, artists
- **General Music Help**: Get information about music theory, history, etc.

### Supported Audio Formats
- MP3 (.mp3)
- WAV (.wav)
- FLAC (.flac)
- OGG (.ogg)
- M4A (.m4a)
- AAC (.aac)

## Configuration

Edit `config.py` to customize:

```python
# Database location
DATABASE_PATH = os.path.expanduser("~/.music_manager.db")

# Music directory
MUSIC_DIRECTORY = os.path.expanduser("~/data/music")

# Supported formats
SUPPORTED_FORMATS = ['.mp3', '.wav', '.flac', '.ogg', '.m4a', '.aac']

# Ollama settings
OLLAMA_URL = "http://localhost:11434"
OLLAMA_MODEL = "qwen3:0.6b"

# Search threshold (0-100)
SEARCH_THRESHOLD = 60
```

## Project Structure

```
music-playlist-manager/
├── main.py                 # Application entry point
├── config.py              # Configuration settings
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── .github/
│   └── copilot-instructions.md
└── src/
    ├── database/          # Database models and management
    │   ├── __init__.py
    │   ├── models.py      # Data models (Song, Playlist, etc.)
    │   └── manager.py     # Database operations
    ├── music/             # Music-related functionality
    │   ├── __init__.py
    │   ├── scanner.py     # Music file scanning and metadata
    │   ├── search.py      # Search algorithms
    │   └── player.py      # Audio playback
    ├── playlist/          # Playlist management
    │   ├── __init__.py
    │   └── manager.py     # Playlist CRUD operations
    ├── chat/              # AI chat functionality
    │   ├── __init__.py
    │   └── ollama_client.py # Ollama integration
    └── cli/               # Command-line interface
        ├── __init__.py
        └── interface.py   # Main CLI implementation
```

## Features in Detail

### Music Scanning
- Recursively scans directories for audio files
- Extracts metadata (title, artist, album, duration) using mutagen
- Handles missing metadata gracefully
- Supports multiple audio formats

### Search System
- Fuzzy string matching for flexible search
- Search by title, artist, album, or general query
- Configurable similarity threshold
- Ranked results by relevance

### Playlist Management
- Create unlimited playlists
- Add/remove songs with search
- Update playlist information
- Duplicate playlists
- View detailed playlist statistics

### Music Player
- Play individual songs or playlists
- Basic controls (play, pause, stop, next, previous)
- Volume control
- Playlist navigation
- Current status display

### AI Integration
- Chat with AI about music
- Get personalized recommendations
- Analyze playlist characteristics
- Music knowledge and trivia
- Context-aware responses based on your library

## Troubleshooting

### Common Issues

1. **No songs found after scanning**
   - Check if music directory exists and contains supported audio files
   - Verify file permissions
   - Check the log file `music_manager.log` for errors

2. **Audio playback not working**
   - Ensure pygame can access your audio system
   - Check volume settings
   - Verify audio files are not corrupted

3. **Ollama chat not working**
   - Ensure Ollama is running: `ollama serve`
   - Verify qwen3:0.6b model is installed: `ollama list`
   - Check network connectivity to localhost:11434

4. **Search not finding songs**
   - Try different search terms
   - Lower the search threshold in `config.py`
   - Ensure songs are properly scanned into database

### Logs
Check `music_manager.log` for detailed error information and debugging.

## Development

### Code Style
- Follow PEP 8 Python style guidelines
- Use type hints where appropriate
- Include docstrings for all functions and classes
- Handle errors gracefully with try-catch blocks

### Testing
Run the application with various music files and test all features:
- Library scanning with different audio formats
- Playlist operations (CRUD)
- Search functionality
- Music playback
- AI chat features

## License

This project is open source. Feel free to modify and distribute according to your needs.

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review log files for error details
3. Ensure all dependencies are properly installed
4. Verify configuration settings in `config.py`
