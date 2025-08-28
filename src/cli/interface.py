"""Command-line interface for the music playlist manager."""

import os
import sys
import logging
from typing import List, Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn
from tabulate import tabulate

from src.database import DatabaseManager, Song, Playlist
from src.music import MusicScanner, MusicSearcher, MusicPlayer
from src.playlist import PlaylistManager
from src.chat import OllamaClient
from config import MUSIC_DIRECTORY


class MusicCLI:
    """Command-line interface for the music playlist manager."""
    
    def __init__(self):
        """Initialize the CLI."""
        self.console = Console()
        self.music_directory = MUSIC_DIRECTORY  # Store as instance variable
        self.db_manager = DatabaseManager()
        self.scanner = MusicScanner(self.db_manager)
        self.searcher = MusicSearcher(self.db_manager)
        self.playlist_manager = PlaylistManager(self.db_manager, self.searcher)
        self.player = MusicPlayer()
        self.ollama_client = OllamaClient()
        
        # Setup logging
        logging.basicConfig(
            level=logging.WARNING,  # Only show warnings and errors
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('music_manager.log'),
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def run(self):
        """Run the main CLI loop."""
        self.console.print(Panel.fit("🎵 Music Playlist Manager 🎵", style="bold blue"))
        
        # Check if music directory exists
        if not os.path.exists(MUSIC_DIRECTORY):
            self.console.print(f"[yellow]Music directory not found: {MUSIC_DIRECTORY}[/yellow]")
            if Confirm.ask("Would you like to scan a different directory?"):
                custom_dir = Prompt.ask("Enter path to music directory")
                if os.path.exists(custom_dir):
                    # Update the scanner's directory for this session
                    pass
                else:
                    self.console.print("[red]Directory not found. Exiting.[/red]")
                    return
        
        # Initial setup
        self._initial_setup()
        
        # Main menu loop
        while True:
            try:
                choice = self._show_main_menu()
                if choice == 'q':
                    break
                self._handle_menu_choice(choice)
            except KeyboardInterrupt:
                self.console.print("\n[yellow]Interrupted by user[/yellow]")
                break
            except Exception as e:
                self.console.print(f"[red]Error: {e}[/red]")
                self.logger.error(f"CLI error: {e}")
        
        self._cleanup()
    
    def _initial_setup(self):
        """Perform initial setup and scanning."""
        self.console.print("\n[blue]Setting up music library...[/blue]")
        
        # Check if database has songs
        songs = self.db_manager.get_all_songs()
        if not songs:
            self.console.print("[yellow]No songs found in database. Scanning music directory...[/yellow]")
            self._scan_music_library()
        else:
            self.console.print(f"[green]Found {len(songs)} songs in database[/green]")
            if Confirm.ask("Would you like to rescan the music library?"):
                self._scan_music_library()
    
    def _scan_music_library(self):
        """Scan the music library and show progress."""
        self.console.print("[blue]Starting music library scan...[/blue]")
        
        # Show a simple spinner while scanning
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console
        ) as progress:
            task = progress.add_task("Scanning music files...", total=None)
            songs_added = self.scanner.scan_directory()
            progress.update(task, completed=100)
        
        self.console.print(f"[green]Scan completed! Added {songs_added} new songs to database.[/green]")
    
    def _show_main_menu(self) -> str:
        """Show the main menu and get user choice."""
        self.console.print("\n" + "="*50)
        self.console.print("[bold cyan]Main Menu[/bold cyan]")
        self.console.print("="*50)
        
        options = [
            ("1", "Playlist Management"),
            ("2", "Music Search & Browse"),
            ("3", "Music Player"),
            ("4", "Library Management"),
            ("5", "Chat with AI Assistant"),
            ("q", "Quit")
        ]
        
        for key, description in options:
            self.console.print(f"[cyan]{key}[/cyan]. {description}")
        
        return Prompt.ask("\nSelect an option", choices=[opt[0] for opt in options])
    
    def _handle_menu_choice(self, choice: str):
        """Handle the user's menu choice."""
        if choice == '1':
            self._playlist_menu()
        elif choice == '2':
            self._search_menu()
        elif choice == '3':
            self._player_menu()
        elif choice == '4':
            self._library_menu()
        elif choice == '5':
            self._chat_menu()
    
    def _playlist_menu(self):
        """Handle playlist management menu."""
        while True:
            self.console.print("\n[bold cyan]Playlist Management[/bold cyan]")
            options = [
                ("1", "Create Playlist"),
                ("2", "List Playlists"),
                ("3", "View Playlist"),
                ("4", "Edit Playlist"),
                ("5", "Delete Playlist"),
                ("6", "Add Song to Playlist"),
                ("7", "Remove Song from Playlist"),
                ("b", "Back to Main Menu")
            ]
            
            for key, description in options:
                self.console.print(f"[cyan]{key}[/cyan]. {description}")
            
            choice = Prompt.ask("Select an option", choices=[opt[0] for opt in options])
            
            if choice == 'b':
                break
            elif choice == '1':
                self._create_playlist()
            elif choice == '2':
                self._list_playlists()
            elif choice == '3':
                self._view_playlist()
            elif choice == '4':
                self._edit_playlist()
            elif choice == '5':
                self._delete_playlist()
            elif choice == '6':
                self._add_song_to_playlist()
            elif choice == '7':
                self._remove_song_from_playlist()
    
    def _create_playlist(self):
        """Create a new playlist."""
        name = Prompt.ask("Enter playlist name")
        description = Prompt.ask("Enter playlist description (optional)", default="")
        
        playlist_id = self.playlist_manager.create_playlist(name, description)
        if playlist_id:
            self.console.print(f"[green]Created playlist '{name}' successfully![/green]")
        else:
            self.console.print(f"[red]Failed to create playlist '{name}'. It may already exist.[/red]")
    
    def _list_playlists(self):
        """List all playlists."""
        playlists = self.playlist_manager.get_all_playlists()
        
        if not playlists:
            self.console.print("[yellow]No playlists found.[/yellow]")
            return
        
        table = Table(title="Your Playlists")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Songs", style="yellow")
        table.add_column("Description", style="white")
        table.add_column("Created", style="dim")
        
        for playlist in playlists:
            song_count = self.db_manager.get_playlist_song_count(playlist.id)
            table.add_row(
                str(playlist.id),
                playlist.name,
                str(song_count),
                playlist.description or "No description",
                playlist.created_at[:10] if playlist.created_at else "Unknown"
            )
        
        self.console.print(table)
    
    def _view_playlist(self):
        """View a specific playlist."""
        playlist_name = Prompt.ask("Enter playlist name or ID")
        
        try:
            playlist_id = int(playlist_name)
        except ValueError:
            playlist_id = playlist_name
        
        info = self.playlist_manager.get_playlist_info(playlist_id)
        if not info:
            self.console.print(f"[red]Playlist '{playlist_name}' not found.[/red]")
            return
        
        # Show playlist info
        self.console.print(f"\n[bold green]Playlist: {info['name']}[/bold green]")
        self.console.print(f"Description: {info['description'] or 'No description'}")
        self.console.print(f"Songs: {info['song_count']}")
        self.console.print(f"Duration: {self._format_duration(info['total_duration'])}")
        
        # Show songs
        songs = info['songs']
        if songs:
            table = Table(title="Songs in Playlist")
            table.add_column("#", style="cyan")
            table.add_column("Title", style="green")
            table.add_column("Artist", style="yellow")
            table.add_column("Album", style="white")
            table.add_column("Duration", style="dim")
            
            for i, song in enumerate(songs, 1):
                table.add_row(
                    str(i),
                    song.title,
                    song.artist,
                    song.album,
                    self._format_duration(song.duration)
                )
            
            self.console.print(table)
        else:
            self.console.print("[yellow]This playlist is empty.[/yellow]")
    
    def _edit_playlist(self):
        """Edit a playlist's information."""
        playlist_name = Prompt.ask("Enter playlist name or ID to edit")
        
        try:
            playlist_id = int(playlist_name)
        except ValueError:
            playlist_id = playlist_name
        
        playlist = self.playlist_manager.get_playlist(playlist_id)
        if not playlist:
            self.console.print(f"[red]Playlist '{playlist_name}' not found.[/red]")
            return
        
        self.console.print(f"Current name: {playlist.name}")
        new_name = Prompt.ask("Enter new name (or press Enter to keep current)", default=playlist.name)
        
        self.console.print(f"Current description: {playlist.description or 'None'}")
        new_description = Prompt.ask("Enter new description (or press Enter to keep current)", default=playlist.description or "")
        
        if self.playlist_manager.update_playlist(playlist_id, new_name, new_description):
            self.console.print("[green]Playlist updated successfully![/green]")
        else:
            self.console.print("[red]Failed to update playlist.[/red]")
    
    def _delete_playlist(self):
        """Delete a playlist."""
        playlist_name = Prompt.ask("Enter playlist name or ID to delete")
        
        try:
            playlist_id = int(playlist_name)
        except ValueError:
            playlist_id = playlist_name
        
        playlist = self.playlist_manager.get_playlist(playlist_id)
        if not playlist:
            self.console.print(f"[red]Playlist '{playlist_name}' not found.[/red]")
            return
        
        if Confirm.ask(f"Are you sure you want to delete playlist '{playlist.name}'?"):
            if self.playlist_manager.delete_playlist(playlist_id):
                self.console.print("[green]Playlist deleted successfully![/green]")
            else:
                self.console.print("[red]Failed to delete playlist.[/red]")
    
    def _add_song_to_playlist(self):
        """Add a song to a playlist."""
        playlist_name = Prompt.ask("Enter playlist name or ID")
        
        try:
            playlist_id = int(playlist_name)
        except ValueError:
            playlist_id = playlist_name
        
        playlist = self.playlist_manager.get_playlist(playlist_id)
        if not playlist:
            self.console.print(f"[red]Playlist '{playlist_name}' not found.[/red]")
            return
        
        search_query = Prompt.ask("Enter song search query (title, artist, or album)")
        results = self.searcher.search_songs(search_query, limit=10)
        
        if not results:
            self.console.print("[yellow]No songs found matching your search.[/yellow]")
            return
        
        # Show search results
        self.console.print("\n[bold]Search Results:[/bold]")
        for i, (song, score) in enumerate(results, 1):
            self.console.print(f"{i}. {song.title} by {song.artist} (Album: {song.album}) - Match: {score}%")
        
        try:
            choice = int(Prompt.ask("Select a song number")) - 1
            if 0 <= choice < len(results):
                selected_song = results[choice][0]
                if self.playlist_manager.add_song_to_playlist(playlist_id, selected_song.id):
                    self.console.print(f"[green]Added '{selected_song.title}' to playlist '{playlist.name}'![/green]")
                else:
                    self.console.print("[red]Failed to add song to playlist.[/red]")
            else:
                self.console.print("[red]Invalid selection.[/red]")
        except ValueError:
            self.console.print("[red]Invalid input.[/red]")
    
    def _remove_song_from_playlist(self):
        """Remove a song from a playlist."""
        playlist_name = Prompt.ask("Enter playlist name or ID")
        
        try:
            playlist_id = int(playlist_name)
        except ValueError:
            playlist_id = playlist_name
        
        playlist = self.playlist_manager.get_playlist(playlist_id)
        if not playlist:
            self.console.print(f"[red]Playlist '{playlist_name}' not found.[/red]")
            return
        
        songs = self.playlist_manager.get_playlist_songs(playlist_id)
        if not songs:
            self.console.print("[yellow]This playlist is empty.[/yellow]")
            return
        
        # Show current songs
        self.console.print(f"\n[bold]Songs in '{playlist.name}':[/bold]")
        for i, song in enumerate(songs, 1):
            self.console.print(f"{i}. {song.title} by {song.artist}")
        
        try:
            choice = int(Prompt.ask("Select a song number to remove")) - 1
            if 0 <= choice < len(songs):
                selected_song = songs[choice]
                if self.playlist_manager.remove_song_from_playlist(playlist_id, selected_song.id):
                    self.console.print(f"[green]Removed '{selected_song.title}' from playlist '{playlist.name}'![/green]")
                else:
                    self.console.print("[red]Failed to remove song from playlist.[/red]")
            else:
                self.console.print("[red]Invalid selection.[/red]")
        except ValueError:
            self.console.print("[red]Invalid input.[/red]")
    
    def _search_menu(self):
        """Handle music search and browse menu."""
        while True:
            self.console.print("\n[bold cyan]Music Search & Browse[/bold cyan]")
            options = [
                ("1", "Search All Songs"),
                ("2", "Search by Title"),
                ("3", "Search by Artist"),
                ("4", "Search by Album"),
                ("5", "Browse All Songs"),
                ("b", "Back to Main Menu")
            ]
            
            for key, description in options:
                self.console.print(f"[cyan]{key}[/cyan]. {description}")
            
            choice = Prompt.ask("Select an option", choices=[opt[0] for opt in options])
            
            if choice == 'b':
                break
            elif choice == '1':
                self._search_all_songs()
            elif choice == '2':
                self._search_by_title()
            elif choice == '3':
                self._search_by_artist()
            elif choice == '4':
                self._search_by_album()
            elif choice == '5':
                self._browse_all_songs()
    
    def _search_all_songs(self):
        """Search all songs with a general query."""
        query = Prompt.ask("Enter search query")
        results = self.searcher.search_songs(query, limit=20)
        self._display_search_results(results)
    
    def _search_by_title(self):
        """Search songs by title."""
        title = Prompt.ask("Enter song title")
        results = self.searcher.search_by_title(title, limit=20)
        self._display_search_results(results)
    
    def _search_by_artist(self):
        """Search songs by artist."""
        artist = Prompt.ask("Enter artist name")
        results = self.searcher.search_by_artist(artist, limit=20)
        self._display_search_results(results)
    
    def _search_by_album(self):
        """Search songs by album."""
        album = Prompt.ask("Enter album name")
        results = self.searcher.search_by_album(album, limit=20)
        self._display_search_results(results)
    
    def _browse_all_songs(self):
        """Browse all songs in the library."""
        songs = self.db_manager.get_all_songs()
        if not songs:
            self.console.print("[yellow]No songs found in library.[/yellow]")
            return
        
        # Convert to search results format
        results = [(song, 100) for song in songs[:50]]  # Limit to first 50
        self._display_search_results(results)
        
        if len(songs) > 50:
            self.console.print(f"[dim]Showing first 50 of {len(songs)} songs total[/dim]")
    
    def _display_search_results(self, results: List[tuple]):
        """Display search results in a table."""
        if not results:
            self.console.print("[yellow]No results found.[/yellow]")
            return
        
        table = Table(title="Search Results")
        table.add_column("#", style="cyan")
        table.add_column("Title", style="green")
        table.add_column("Artist", style="yellow")
        table.add_column("Album", style="white")
        table.add_column("Duration", style="dim")
        table.add_column("Match", style="magenta")
        
        for i, (song, score) in enumerate(results, 1):
            table.add_row(
                str(i),
                song.title,
                song.artist,
                song.album,
                self._format_duration(song.duration),
                f"{score}%"
            )
        
        self.console.print(table)
    
    def _player_menu(self):
        """Handle music player menu."""
        while True:
            self.console.print("\n[bold cyan]Music Player[/bold cyan]")
            
            # Show current status
            if self.player.current_song:
                status = "Playing" if self.player.is_song_playing() else "Paused" if self.player.is_paused else "Stopped"
                self.console.print(f"Current: {self.player.current_song.title} by {self.player.current_song.artist} - {status}")
            else:
                self.console.print("No song loaded")
            
            options = [
                ("1", "Play Song"),
                ("2", "Play Playlist"),
                ("3", "Pause/Resume"),
                ("4", "Stop"),
                ("5", "Next Song"),
                ("6", "Previous Song"),
                ("7", "Set Volume"),
                ("8", "Player Status"),
                ("b", "Back to Main Menu")
            ]
            
            for key, description in options:
                self.console.print(f"[cyan]{key}[/cyan]. {description}")
            
            choice = Prompt.ask("Select an option", choices=[opt[0] for opt in options])
            
            if choice == 'b':
                break
            elif choice == '1':
                self._play_song()
            elif choice == '2':
                self._play_playlist()
            elif choice == '3':
                self._pause_resume()
            elif choice == '4':
                self._stop_playback()
            elif choice == '5':
                self._next_song()
            elif choice == '6':
                self._previous_song()
            elif choice == '7':
                self._set_volume()
            elif choice == '8':
                self._show_player_status()
    
    def _play_song(self):
        """Play a single song."""
        query = Prompt.ask("Enter song search query")
        results = self.searcher.search_songs(query, limit=10)
        
        if not results:
            self.console.print("[yellow]No songs found.[/yellow]")
            return
        
        # Show results and let user choose
        self.console.print("\n[bold]Search Results:[/bold]")
        for i, (song, score) in enumerate(results, 1):
            self.console.print(f"{i}. {song.title} by {song.artist}")
        
        try:
            choice = int(Prompt.ask("Select a song number")) - 1
            if 0 <= choice < len(results):
                selected_song = results[choice][0]
                if self.player.load_song(selected_song) and self.player.play():
                    self.console.print(f"[green]Now playing: {selected_song.title} by {selected_song.artist}[/green]")
                else:
                    self.console.print("[red]Failed to play song.[/red]")
            else:
                self.console.print("[red]Invalid selection.[/red]")
        except ValueError:
            self.console.print("[red]Invalid input.[/red]")
    
    def _play_playlist(self):
        """Play a playlist."""
        playlist_name = Prompt.ask("Enter playlist name or ID")
        
        try:
            playlist_id = int(playlist_name)
        except ValueError:
            playlist_id = playlist_name
        
        playlist = self.playlist_manager.get_playlist(playlist_id)
        if not playlist:
            self.console.print(f"[red]Playlist '{playlist_name}' not found.[/red]")
            return
        
        songs = self.playlist_manager.get_playlist_songs(playlist_id)
        if not songs:
            self.console.print("[yellow]This playlist is empty.[/yellow]")
            return
        
        if self.player.play_playlist(songs):
            self.console.print(f"[green]Now playing playlist: {playlist.name} ({len(songs)} songs)[/green]")
        else:
            self.console.print("[red]Failed to play playlist.[/red]")
    
    def _pause_resume(self):
        """Pause or resume playback."""
        if self.player.is_song_playing():
            self.player.pause()
            self.console.print("[yellow]Playback paused.[/yellow]")
        elif self.player.is_paused:
            self.player.play()
            self.console.print("[green]Playback resumed.[/green]")
        else:
            self.console.print("[yellow]No song is currently playing.[/yellow]")
    
    def _stop_playback(self):
        """Stop playback."""
        self.player.stop()
        self.console.print("[yellow]Playback stopped.[/yellow]")
    
    def _next_song(self):
        """Play next song in playlist."""
        if self.player.next_song():
            current = self.player.get_current_song()
            self.console.print(f"[green]Now playing: {current.title} by {current.artist}[/green]")
        else:
            self.console.print("[yellow]No next song available.[/yellow]")
    
    def _previous_song(self):
        """Play previous song in playlist."""
        if self.player.previous_song():
            current = self.player.get_current_song()
            self.console.print(f"[green]Now playing: {current.title} by {current.artist}[/green]")
        else:
            self.console.print("[yellow]No previous song available.[/yellow]")
    
    def _set_volume(self):
        """Set playback volume."""
        try:
            volume = float(Prompt.ask("Enter volume (0.0 to 1.0)", default=str(self.player.get_volume())))
            self.player.set_volume(volume)
            self.console.print(f"[green]Volume set to {volume:.1%}[/green]")
        except ValueError:
            self.console.print("[red]Invalid volume value.[/red]")
    
    def _show_player_status(self):
        """Show detailed player status."""
        info = self.player.get_playlist_info()
        
        status_table = Table(title="Player Status")
        status_table.add_column("Property", style="cyan")
        status_table.add_column("Value", style="green")
        
        status_table.add_row("Current Song", info.get('current_song', 'None'))
        status_table.add_row("Playlist Songs", str(info.get('total_songs', 0)))
        status_table.add_row("Current Position", f"{info.get('current_index', 0) + 1}/{info.get('total_songs', 0)}")
        status_table.add_row("Playing", "Yes" if info.get('is_playing') else "No")
        status_table.add_row("Paused", "Yes" if info.get('is_paused') else "No")
        status_table.add_row("Volume", f"{info.get('volume', 0):.1%}")
        
        self.console.print(status_table)
    
    def _library_menu(self):
        """Handle library management menu."""
        while True:
            self.console.print("\n[bold cyan]Library Management[/bold cyan]")
            options = [
                ("1", "Rescan Music Library"),
                ("2", "Library Statistics"),
                ("3", "Scan Custom Directory"),
                ("b", "Back to Main Menu")
            ]
            
            for key, description in options:
                self.console.print(f"[cyan]{key}[/cyan]. {description}")
            
            choice = Prompt.ask("Select an option", choices=[opt[0] for opt in options])
            
            if choice == 'b':
                break
            elif choice == '1':
                self._rescan_library()
            elif choice == '2':
                self._show_library_stats()
            elif choice == '3':
                self._scan_custom_directory()
    
    def _rescan_library(self):
        """Rescan the music library."""
        if Confirm.ask("This will scan for new music files. Continue?"):
            self._scan_music_library()
    
    def _show_library_stats(self):
        """Show library statistics."""
        songs = self.db_manager.get_all_songs()
        playlists = self.db_manager.get_all_playlists()
        
        if not songs:
            self.console.print("[yellow]No songs in library.[/yellow]")
            return
        
        # Calculate statistics
        total_duration = sum(song.duration for song in songs)
        artists = set(song.artist for song in songs)
        albums = set(song.album for song in songs)
        
        stats_table = Table(title="Library Statistics")
        stats_table.add_column("Statistic", style="cyan")
        stats_table.add_column("Value", style="green")
        
        stats_table.add_row("Total Songs", str(len(songs)))
        stats_table.add_row("Total Artists", str(len(artists)))
        stats_table.add_row("Total Albums", str(len(albums)))
        stats_table.add_row("Total Playlists", str(len(playlists)))
        stats_table.add_row("Total Duration", self._format_duration(total_duration))
        
        self.console.print(stats_table)
    
    def _scan_custom_directory(self):
        """Scan a custom directory for music."""
        directory = Prompt.ask("Enter directory path to scan")
        if not os.path.exists(directory):
            self.console.print(f"[red]Directory not found: {directory}[/red]")
            return
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console
        ) as progress:
            task = progress.add_task(f"Scanning {directory}...", total=None)
            songs_added = self.scanner.scan_directory(directory)
            progress.update(task, completed=100)
        
        self.console.print(f"[green]Scan completed! Added {songs_added} songs from {directory}.[/green]")
    
    def _chat_menu(self):
        """Handle AI chat menu."""
        if not self.ollama_client.is_available():
            self.console.print("[red]Ollama is not available. Please make sure Ollama is running and qwen3:0.6b model is installed.[/red]")
            self.console.print("Visit https://ollama.ai for installation instructions.")
            return
        
        self.console.print("\n[bold cyan]🤖 AI Music Assistant[/bold cyan]")
        self.console.print("[dim]Type 'quit' to exit chat, 'help' for commands[/dim]")
        
        while True:
            try:
                user_input = Prompt.ask("\n[bold blue]You[/bold blue]")
                
                if user_input.lower() in ['quit', 'exit', 'q']:
                    break
                elif user_input.lower() == 'help':
                    self._show_chat_help()
                    continue
                elif user_input.lower().startswith('recommend'):
                    self._get_recommendations()
                    continue
                elif user_input.lower().startswith('analyze'):
                    self._analyze_playlist_with_ai()
                    continue
                
                # Regular chat
                context = self._build_music_context()
                
                with Progress(
                    SpinnerColumn(),
                    TextColumn("Thinking..."),
                    console=self.console
                ) as progress:
                    task = progress.add_task("", total=None)
                    response = self.ollama_client.chat(user_input, context)
                    progress.update(task, completed=100)
                
                if response:
                    self.console.print(f"\n[bold green]AI Assistant[/bold green]: {response}")
                else:
                    self.console.print("[red]Sorry, I couldn't process your request. Please try again.[/red]")
                    
            except KeyboardInterrupt:
                break
    
    def _show_chat_help(self):
        """Show chat help commands."""
        help_text = """
[bold cyan]Available Commands:[/bold cyan]
• [green]recommend[/green] - Get personalized music recommendations
• [green]analyze[/green] - Analyze a playlist with AI
• [green]help[/green] - Show this help
• [green]quit[/green] - Exit chat

[bold cyan]Example Questions:[/bold cyan]
• "What are some good rock bands similar to Led Zeppelin?"
• "I'm feeling happy, what music should I listen to?"
• "Tell me about jazz music history"
• "What's a good playlist for studying?"
        """
        self.console.print(Panel(help_text, title="Chat Help"))
    
    def _get_recommendations(self):
        """Get AI music recommendations."""
        # Build user preferences from library
        songs = self.db_manager.get_all_songs()
        if not songs:
            self.console.print("[yellow]No songs in library for recommendations.[/yellow]")
            return
        
        # Get top artists and recent songs
        artists = {}
        for song in songs:
            artists[song.artist] = artists.get(song.artist, 0) + 1
        
        top_artists = sorted(artists.items(), key=lambda x: x[1], reverse=True)[:5]
        recent_songs = songs[-10:]  # Last 10 songs (assuming they're ordered)
        
        preferences = {
            'favorite_artists': [artist for artist, count in top_artists],
            'recent_songs': [{'title': song.title, 'artist': song.artist} for song in recent_songs]
        }
        
        with Progress(
            SpinnerColumn(),
            TextColumn("Getting recommendations..."),
            console=self.console
        ) as progress:
            task = progress.add_task("", total=None)
            recommendations = self.ollama_client.get_music_recommendations(preferences)
            progress.update(task, completed=100)
        
        if recommendations:
            self.console.print(f"\n[bold green]🎵 Music Recommendations[/bold green]:\n{recommendations}")
        else:
            self.console.print("[red]Sorry, I couldn't generate recommendations at this time.[/red]")
    
    def _analyze_playlist_with_ai(self):
        """Analyze a playlist with AI."""
        playlist_name = Prompt.ask("Enter playlist name or ID to analyze")
        
        try:
            playlist_id = int(playlist_name)
        except ValueError:
            playlist_id = playlist_name
        
        info = self.playlist_manager.get_playlist_info(playlist_id)
        if not info:
            self.console.print(f"[red]Playlist '{playlist_name}' not found.[/red]")
            return
        
        with Progress(
            SpinnerColumn(),
            TextColumn("Analyzing playlist..."),
            console=self.console
        ) as progress:
            task = progress.add_task("", total=None)
            analysis = self.ollama_client.analyze_playlist(info)
            progress.update(task, completed=100)
        
        if analysis:
            self.console.print(f"\n[bold green]🎵 Playlist Analysis[/bold green]:\n{analysis}")
        else:
            self.console.print("[red]Sorry, I couldn't analyze the playlist at this time.[/red]")
    
    def _build_music_context(self) -> str:
        """Build context about user's music library for AI."""
        songs = self.db_manager.get_all_songs()
        if not songs:
            return "User has no songs in their library."
        
        # Get basic stats
        artists = set(song.artist for song in songs)
        albums = set(song.album for song in songs)
        playlists = self.db_manager.get_all_playlists()
        
        context = f"""User's Music Library:
- Total songs: {len(songs)}
- Artists: {len(artists)}
- Albums: {len(albums)}
- Playlists: {len(playlists)}"""
        
        # Add top artists
        if len(songs) > 0:
            artist_counts = {}
            for song in songs:
                artist_counts[song.artist] = artist_counts.get(song.artist, 0) + 1
            
            top_artists = sorted(artist_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            if top_artists:
                context += f"\nTop artists: {', '.join([artist for artist, count in top_artists])}"
        
        return context
    
    def _format_duration(self, seconds: int) -> str:
        """Format duration in seconds to human-readable format."""
        if seconds < 60:
            return f"{seconds}s"
        elif seconds < 3600:
            minutes = seconds // 60
            remaining_seconds = seconds % 60
            return f"{minutes}:{remaining_seconds:02d}"
        else:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            return f"{hours}:{minutes:02d}:00"
    
    def _cleanup(self):
        """Clean up resources before exit."""
        self.console.print("\n[yellow]Shutting down...[/yellow]")
        try:
            self.player.cleanup()
        except:
            pass
        self.console.print("[green]Goodbye! 🎵[/green]")
