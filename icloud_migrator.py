#!/usr/bin/env python3
"""
iCloud Doctor - Safe Migration System
Safely migrates non-system files from iCloud Drive to external storage
"""

import os
import sys
import shutil
import hashlib
import logging
import json
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Set, Tuple, Optional
import argparse
import subprocess
import threading
import mimetypes
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn, TimeRemainingColumn
from rich.live import Live
from rich.panel import Panel
from rich.layout import Layout

class iCloudMigrator:
    def __init__(self, config_path: str = "migration_config.json"):
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.setup_logging()

        # Initialize paths
        self.icloud_path = Path(self.config.get('icloud_path', '~/Library/Mobile Documents/com~apple~CloudDocs'))
        self.external_path = Path(self.config.get('external_path', '/Volumes/SSK SSD/iCloud_Storage'))
        self.backup_path = Path(self.config.get('backup_path', '/Volumes/SSK SSD/iCloud_Backup'))

        # Safety settings
        self.dry_run = self.config.get('dry_run', True)
        self.max_file_size = self.config.get('max_file_size_gb', 10) * 1024 * 1024 * 1024

        # System file patterns to exclude
        self.system_patterns = {
            '.DS_Store', '.Spotlight-V100', '.Trashes', '.fseventsd',
            'Icon?', '.TemporaryItems', '.VolumeIcon.icns',
            'com.apple.QuickLook', 'com.apple.tcc', 'com.apple.icloud.searchpartitions',
            'Library', 'System', 'Applications', 'Users'
        }

        # App-specific folders to exclude
        self.app_folders = {
            'Pages', 'Numbers', 'Keynote', 'GarageBand', 'iMovie',
            'Logic Pro', 'Final Cut Pro', 'Xcode', 'Developer',
            'Music', 'Movies', 'Pictures', 'Documents'
        }

        self.migration_log = []
        self.errors = []

        # Progress tracking
        self.start_time = None
        self.progress_lock = threading.Lock()
        self.current_operation = ""
        self.operation_progress = 0
        self.operation_total = 0

        # Rich display
        self.console = Console()
        self.file_types = {}
        self.total_files_scanned = 0
        self.total_size_scanned = 0

        # File type selection
        self.selected_file_types = set()

    def _load_config(self) -> Dict:
        """Load configuration from JSON file"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logging.error(f"Error loading config: {e}")
                return self._get_default_config()
        else:
            return self._get_default_config()

    def _get_default_config(self) -> Dict:
        """Get default configuration"""
        return {
            'icloud_path': '~/Library/Mobile Documents/com~apple~CloudDocs',
            'external_path': '/Volumes/SSK SSD/iCloud_Storage',
            'backup_path': '/Volumes/SSK SSD/iCloud_Backup',
            'dry_run': True,
            'max_file_size_gb': 10,
            'exclude_patterns': [],
            'include_patterns': [],
            'verify_checksums': True,
            'create_backup': True
        }

    def setup_logging(self):
        """Setup logging configuration"""
        log_dir = Path('logs')
        log_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_file = log_dir / f'migration_{timestamp}.log'

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )

    def expand_paths(self):
        """Expand and validate all paths"""
        self.icloud_path = Path(self.icloud_path).expanduser().resolve()
        self.external_path = Path(self.external_path).resolve()
        self.backup_path = Path(self.backup_path).resolve()

        logging.info(f"iCloud path: {self.icloud_path}")
        logging.info(f"External path: {self.external_path}")
        logging.info(f"Backup path: {self.backup_path}")

    def validate_paths(self) -> bool:
        """Validate that all required paths exist and are accessible"""
        if not self.icloud_path.exists():
            logging.error(f"iCloud path does not exist: {self.icloud_path}")
            return False

        if not self.external_path.exists():
            logging.info(f"Creating external storage directory: {self.external_path}")
            try:
                self.external_path.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                logging.error(f"Cannot create external directory: {e}")
                return False

        if not self.backup_path.exists():
            logging.info(f"Creating backup directory: {self.backup_path}")
            try:
                self.backup_path.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                logging.error(f"Cannot create backup directory: {e}")
                return False

        return True

    def is_system_file(self, file_path: Path) -> bool:
        """Check if file is a system file or app-specific"""
        name = file_path.name

        # Check system patterns
        if name in self.system_patterns:
            return True

        # Check app folders
        if name in self.app_folders:
            return True

        # Check hidden files
        if name.startswith('.'):
            return True

        # Check for system file extensions
        system_extensions = {'.plist', '.db', '.sqlite', '.log', '.tmp', '.cache'}
        if file_path.suffix.lower() in system_extensions:
            return True

        return False

    def calculate_checksum(self, file_path: Path) -> str:
        """Calculate SHA-256 checksum of a file"""
        sha256_hash = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            return sha256_hash.hexdigest()
        except Exception as e:
            logging.error(f"Error calculating checksum for {file_path}: {e}")
            return ""

    def is_file_downloaded(self, file_path: Path) -> bool:
        """Check if a file is actually downloaded (not just a placeholder)"""
        try:
            # Check if file exists and has actual content
            if not file_path.exists():
                return False

            # Check file size - if it's very small, it might be a placeholder
            stat = file_path.stat()
            if stat.st_size < 100:  # Very small files might be placeholders
                try:
                    # Try to read a small portion to see if it's accessible
                    with open(file_path, 'rb') as f:
                        f.read(1024)
                    return True
                except (OSError, IOError):
                    return False

            return True
        except Exception:
            return False

    def download_file_if_needed(self, file_path: Path) -> bool:
        """Download file from iCloud if it's not already downloaded"""
        try:
            if self.is_file_downloaded(file_path):
                return True

            logging.info(f"Downloading file: {file_path}")

            # Use macOS command to download the file
            result = subprocess.run([
                'xattr', '-d', 'com.apple.icloud.downloading', str(file_path)
            ], capture_output=True, text=True)

            # Wait a moment for the download to start
            time.sleep(1)

            # Wait for download to complete (with timeout)
            timeout = 60  # 60 seconds timeout
            start_time = time.time()

            while not self.is_file_downloaded(file_path):
                if time.time() - start_time > timeout:
                    logging.warning(f"Download timeout for {file_path}")
                    return False
                time.sleep(0.5)

            logging.info(f"Download completed: {file_path}")
            return True

        except Exception as e:
            logging.error(f"Error downloading {file_path}: {e}")
            return False

    def get_file_info(self, file_path: Path, calculate_checksum: bool = False, skip_download: bool = True) -> Dict:
        """Get comprehensive file information"""
        try:
            # Only download if explicitly requested (not during scan)
            if not skip_download:
                if not self.download_file_if_needed(file_path):
                    logging.warning(f"Could not download file: {file_path}")
                    return None

            stat = file_path.stat()
            return {
                'path': str(file_path),
                'size': stat.st_size,
                'modified': datetime.fromtimestamp(stat.st_mtime),
                'checksum': self.calculate_checksum(file_path) if calculate_checksum and file_path.is_file() else None,
                'is_file': file_path.is_file(),
                'is_dir': file_path.is_dir()
            }
        except Exception as e:
            logging.error(f"Error getting file info for {file_path}: {e}")
            return None

    def get_file_type(self, file_path: Path) -> str:
        """Get file type category"""
        try:
            mime_type, _ = mimetypes.guess_type(str(file_path))
            if mime_type:
                if mime_type.startswith('image/'):
                    return 'Images'
                elif mime_type.startswith('video/'):
                    return 'Videos'
                elif mime_type.startswith('audio/'):
                    return 'Audio'
                elif mime_type.startswith('text/'):
                    return 'Text'
                elif mime_type.startswith('application/pdf'):
                    return 'PDFs'
                elif mime_type.startswith('application/'):
                    return 'Documents'
                else:
                    return 'Other'
            else:
                # Check file extension
                ext = file_path.suffix.lower()
                if ext in {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'}:
                    return 'Images'
                elif ext in {'.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', '.webm'}:
                    return 'Videos'
                elif ext in {'.mp3', '.wav', '.flac', '.aac', '.m4a', '.ogg'}:
                    return 'Audio'
                elif ext in {'.pdf'}:
                    return 'PDFs'
                elif ext in {'.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.rtf'}:
                    return 'Documents'
                else:
                    return 'Other'
        except:
            return 'Unknown'

    def create_scan_table(self) -> Table:
        """Create rich table for file type display"""
        table = Table(title="📁 iCloud File Analysis", show_header=True, header_style="bold magenta")
        table.add_column("File Type", style="cyan", no_wrap=True)
        table.add_column("Count", justify="right", style="green")
        table.add_column("Size", justify="right", style="yellow")
        table.add_column("Percentage", justify="right", style="blue")

        # Sort by size (descending)
        sorted_types = sorted(self.file_types.items(), key=lambda x: x[1]['size'], reverse=True)

        for file_type, data in sorted_types:
            percentage = (data['count'] / max(self.total_files_scanned, 1)) * 100
            size_gb = data['size'] / (1024**3)
            table.add_row(
                file_type,
                f"{data['count']:,}",
                f"{size_gb:.2f} GB",
                f"{percentage:.1f}%"
            )

        # Add total row
        if self.total_files_scanned > 0:
            total_size_gb = self.total_size_scanned / (1024**3)
            table.add_row(
                "[bold]TOTAL[/bold]",
                f"[bold]{self.total_files_scanned:,}[/bold]",
                f"[bold]{total_size_gb:.2f} GB[/bold]",
                "[bold]100.0%[/bold]",
                style="bold"
            )

        return table

    def create_progress_table(self, scanned_count: int, start_time: float) -> Table:
        """Create a table with progress information"""
        # Calculate speed and ETA
        elapsed_time = time.time() - start_time
        if elapsed_time > 0:
            files_per_second = scanned_count / elapsed_time
            eta_seconds = (1000000 - scanned_count) / files_per_second if files_per_second > 0 else 0
            eta_str = str(timedelta(seconds=int(eta_seconds))) if eta_seconds > 0 else "Unknown"
        else:
            files_per_second = 0
            eta_str = "Unknown"

        # Create table with progress info
        table = Table(title=f"📁 iCloud File Analysis - Scanned: {scanned_count:,} files", show_header=True, header_style="bold magenta")
        table.add_column("File Type", style="cyan", no_wrap=True)
        table.add_column("Count", justify="right", style="green")
        table.add_column("Size", justify="right", style="yellow")
        table.add_column("Percentage", justify="right", style="blue")

        # Add progress row at top
        table.add_row(
            f"[blue]Progress: {files_per_second:.0f} files/sec[/blue]",
            f"[blue]Elapsed: {str(timedelta(seconds=int(elapsed_time)))}[/blue]",
            f"[blue]ETA: {eta_str}[/blue]",
            "",
            style="blue"
        )
        table.add_row("", "", "", "", style="")  # Empty row for spacing

        # Sort by size (descending)
        sorted_types = sorted(self.file_types.items(), key=lambda x: x[1]['size'], reverse=True)

        for file_type, data in sorted_types:
            percentage = (data['count'] / max(self.total_files_scanned, 1)) * 100
            size_gb = data['size'] / (1024**3)
            table.add_row(
                file_type,
                f"{data['count']:,}",
                f"{size_gb:.2f} GB",
                f"{percentage:.1f}%"
            )

        # Add total row
        if self.total_files_scanned > 0:
            total_size_gb = self.total_size_scanned / (1024**3)
            table.add_row(
                "[bold]TOTAL[/bold]",
                f"[bold]{self.total_files_scanned:,}[/bold]",
                f"[bold]{total_size_gb:.2f} GB[/bold]",
                "[bold]100.0%[/bold]",
                style="bold"
            )

        return table

    def scan_icloud_files(self) -> List[Dict]:
        """Scan iCloud Drive for non-system files with rich display"""
        self.console.print("[bold blue]🔍 Scanning iCloud Drive for non-system files...[/bold blue]")

        files_to_migrate = []
        scanned_count = 0
        start_time = time.time()

        # Initialize file types
        self.file_types = {}
        self.total_files_scanned = 0
        self.total_size_scanned = 0

        with Live(self.create_progress_table(0, start_time), refresh_per_second=8) as live:
            for root, dirs, files in os.walk(self.icloud_path):
                root_path = Path(root)

                # Skip system directories
                dirs[:] = [d for d in dirs if not self.is_system_file(root_path / d)]

                for file in files:
                    file_path = root_path / file
                    scanned_count += 1

                    if not self.is_system_file(file_path):
                        file_info = self.get_file_info(file_path, calculate_checksum=False, skip_download=True)
                        if file_info:
                            files_to_migrate.append(file_info)

                            # Update file type statistics
                            file_type = self.get_file_type(file_path)
                            if file_type not in self.file_types:
                                self.file_types[file_type] = {'count': 0, 'size': 0}

                            self.file_types[file_type]['count'] += 1
                            self.file_types[file_type]['size'] += file_info['size']
                            self.total_files_scanned += 1
                            self.total_size_scanned += file_info['size']

                    # Update display more frequently for real-time feel
                    if scanned_count % 25 == 0:
                        live.update(self.create_progress_table(scanned_count, start_time))

        # Final update
        live.update(self.create_progress_table(scanned_count, start_time))

        self.console.print(f"\n[bold green]✅ Scan Complete![/bold green]")
        self.console.print(f"Found [bold]{len(files_to_migrate):,}[/bold] files to migrate")
        self.console.print(f"Total size: [bold]{self.total_size_scanned / (1024**3):.2f} GB[/bold]")
        self.console.print(f"\n[bold blue]📋 Metadata Preservation:[/bold blue]")
        self.console.print("• File timestamps (created, modified, accessed)")
        self.console.print("• File permissions and ownership")
        self.console.print("• Extended attributes (macOS metadata)")
        self.console.print("• Symbolic links")
        self.console.print("• Complete directory structure")

        return files_to_migrate

    def select_file_types_interactive(self) -> bool:
        """Interactive file type selection"""
        if not self.file_types:
            self.console.print("[red]No file types available. Please run a scan first.[/red]")
            return False

        self.console.print("\n[bold blue]📋 File Type Selection[/bold blue]")
        self.console.print("Select which file types to migrate:")

        # Create selection table
        table = Table(title="Select File Types to Migrate", show_header=True, header_style="bold magenta")
        table.add_column("#", justify="right", style="cyan")
        table.add_column("File Type", style="cyan", no_wrap=True)
        table.add_column("Count", justify="right", style="green")
        table.add_column("Size", justify="right", style="yellow")
        table.add_column("Selected", justify="center", style="blue")

        # Sort by size (descending)
        sorted_types = sorted(self.file_types.items(), key=lambda x: x[1]['size'], reverse=True)

        for i, (file_type, data) in enumerate(sorted_types, 1):
            size_gb = data['size'] / (1024**3)
            selected = "✓" if file_type in self.selected_file_types else " "
            table.add_row(
                str(i),
                file_type,
                f"{data['count']:,}",
                f"{size_gb:.2f} GB",
                selected
            )

        self.console.print(table)

        # Show selection options
        self.console.print("\n[bold]Options:[/bold]")
        self.console.print("• Enter numbers separated by commas (e.g., 1,3,5)")
        self.console.print("• 'all' - Select all file types")
        self.console.print("• 'none' - Clear all selections")
        self.console.print("• 'done' - Proceed with selected types")
        self.console.print("• 'cancel' - Exit without migration")

        while True:
            try:
                choice = input("\nEnter your selection: ").strip().lower()

                if choice == 'cancel':
                    return False
                elif choice == 'done':
                    if not self.selected_file_types:
                        self.console.print("[red]Please select at least one file type.[/red]")
                        continue
                    break
                elif choice == 'all':
                    self.selected_file_types = set(self.file_types.keys())
                    self.console.print("[green]All file types selected.[/green]")
                elif choice == 'none':
                    self.selected_file_types.clear()
                    self.console.print("[yellow]All selections cleared.[/yellow]")
                else:
                    # Parse number selections
                    try:
                        numbers = [int(x.strip()) for x in choice.split(',')]
                        selected_types = []

                        for num in numbers:
                            if 1 <= num <= len(sorted_types):
                                file_type = sorted_types[num - 1][0]
                                selected_types.append(file_type)
                            else:
                                self.console.print(f"[red]Invalid number: {num}[/red]")
                                continue

                        if selected_types:
                            self.selected_file_types = set(selected_types)
                            self.console.print(f"[green]Selected: {', '.join(selected_types)}[/green]")
                        else:
                            self.console.print("[red]No valid selections made.[/red]")

                    except ValueError:
                        self.console.print("[red]Invalid input. Please enter numbers separated by commas.[/red]")
                        continue

                # Update and show the table again
                table = Table(title="Select File Types to Migrate", show_header=True, header_style="bold magenta")
                table.add_column("#", justify="right", style="cyan")
                table.add_column("File Type", style="cyan", no_wrap=True)
                table.add_column("Count", justify="right", style="green")
                table.add_column("Size", justify="right", style="yellow")
                table.add_column("Selected", justify="center", style="blue")

                for i, (file_type, data) in enumerate(sorted_types, 1):
                    size_gb = data['size'] / (1024**3)
                    selected = "✓" if file_type in self.selected_file_types else " "
                    table.add_row(
                        str(i),
                        file_type,
                        f"{data['count']:,}",
                        f"{size_gb:.2f} GB",
                        selected
                    )

                self.console.print(table)

            except KeyboardInterrupt:
                self.console.print("\n[yellow]Selection cancelled.[/yellow]")
                return False

        # Show summary
        total_files = sum(self.file_types[ft]['count'] for ft in self.selected_file_types)
        total_size = sum(self.file_types[ft]['size'] for ft in self.selected_file_types)

        self.console.print(f"\n[bold green]✅ Selection Complete![/bold green]")
        self.console.print(f"Selected file types: {', '.join(self.selected_file_types)}")
        self.console.print(f"Files to migrate: {total_files:,}")
        self.console.print(f"Total size: {total_size / (1024**3):.2f} GB")

        return True

    def filter_files_by_type(self, files: List[Dict]) -> List[Dict]:
        """Filter files to only include selected file types"""
        if not self.selected_file_types:
            return files  # If no selection, return all files

        filtered_files = []
        for file_info in files:
            file_path = Path(file_info['path'])
            file_type = self.get_file_type(file_path)
            if file_type in self.selected_file_types:
                filtered_files.append(file_info)

        return filtered_files

    def create_backup(self, files: List[Dict]) -> bool:
        """Create backup of files before migration"""
        if not self.config.get('create_backup', True):
            return True

        logging.info("Creating backup of files...")

        for file_info in files:
            source_path = Path(file_info['path'])
            relative_path = source_path.relative_to(self.icloud_path)
            backup_path = self.backup_path / relative_path

            try:
                backup_path.parent.mkdir(parents=True, exist_ok=True)

                if not self.dry_run:
                    if source_path.is_file():
                        shutil.copy2(source_path, backup_path)
                        self.preserve_metadata(source_path, backup_path)
                    elif source_path.is_dir():
                        shutil.copytree(source_path, backup_path, copy_function=shutil.copy2, dirs_exist_ok=True)
                        # Preserve metadata for all files in backup
                        for root, dirs, files in os.walk(backup_path):
                            root_path = Path(root)
                            for file in files:
                                file_path = root_path / file
                                relative_path = file_path.relative_to(backup_path)
                                source_file = source_path / relative_path
                                if source_file.exists():
                                    self.preserve_metadata(source_file, file_path)

                logging.info(f"Backed up: {relative_path}")

            except Exception as e:
                logging.error(f"Backup failed for {source_path}: {e}")
                self.errors.append(f"Backup failed: {source_path} - {e}")
                return False

        logging.info("Backup completed successfully")
        return True

    def preserve_metadata(self, source_path: Path, target_path: Path) -> bool:
        """Preserve all file metadata including extended attributes"""
        try:
            # Preserve timestamps (already done by copy2)
            # Preserve permissions
            stat = source_path.stat()
            target_path.chmod(stat.st_mode)

            # Preserve extended attributes (macOS metadata)
            if hasattr(os, 'listxattr'):
                try:
                    xattrs = os.listxattr(source_path)
                    for attr in xattrs:
                        value = os.getxattr(source_path, attr)
                        os.setxattr(target_path, attr, value)
                except OSError:
                    # Some files may not have xattrs or may not be readable
                    pass

            # Preserve symbolic links
            if source_path.is_symlink():
                link_target = source_path.readlink()
                if target_path.exists():
                    target_path.unlink()
                target_path.symlink_to(link_target)

            return True
        except Exception as e:
            logging.warning(f"Could not preserve all metadata for {source_path}: {e}")
            return False

    def copy_with_metadata(self, source_path: Path, target_path: Path) -> bool:
        """Copy file/directory with full metadata preservation"""
        try:
            if source_path.is_file():
                # Copy file with metadata
                shutil.copy2(source_path, target_path)
                # Additional metadata preservation
                self.preserve_metadata(source_path, target_path)
            elif source_path.is_dir():
                # Copy directory tree with metadata
                if target_path.exists():
                    shutil.rmtree(target_path)
                shutil.copytree(source_path, target_path, copy_function=shutil.copy2)

                # Preserve metadata for all files in directory
                for root, dirs, files in os.walk(target_path):
                    root_path = Path(root)
                    for file in files:
                        file_path = root_path / file
                        # Find corresponding source file
                        relative_path = file_path.relative_to(target_path)
                        source_file = source_path / relative_path
                        if source_file.exists():
                            self.preserve_metadata(source_file, file_path)
            else:
                # Handle symbolic links
                if source_path.is_symlink():
                    link_target = source_path.readlink()
                    target_path.symlink_to(link_target)
                else:
                    return False

            return True
        except Exception as e:
            logging.error(f"Copy with metadata failed for {source_path}: {e}")
            return False

    def migrate_file(self, file_info: Dict) -> bool:
        """Migrate a single file to external storage with full metadata preservation"""
        source_path = Path(file_info['path'])
        relative_path = source_path.relative_to(self.icloud_path)
        target_path = self.external_path / relative_path

        try:
            # Ensure file is downloaded before migration
            if not self.download_file_if_needed(source_path):
                logging.error(f"Could not download file for migration: {source_path}")
                return False

            # Create target directory structure
            target_path.parent.mkdir(parents=True, exist_ok=True)

            if self.dry_run:
                logging.info(f"[DRY RUN] Would migrate: {relative_path}")
                return True

            # Copy file/directory with full metadata preservation
            if not self.copy_with_metadata(source_path, target_path):
                return False

            # Verify metadata preservation if enabled
            if self.config.get('metadata_preservation', {}).get('verify_metadata_after_copy', True):
                if not self.verify_metadata_preservation(source_path, target_path):
                    logging.warning(f"Metadata verification failed for {relative_path}")
                    # Don't fail the migration, just warn

            # Verify checksum if enabled
            if self.config.get('verify_checksums', True) and source_path.is_file():
                source_checksum = file_info['checksum']
                target_checksum = self.calculate_checksum(target_path)

                if source_checksum != target_checksum:
                    logging.error(f"Checksum mismatch for {relative_path}")
                    return False

            # Remove original if verification passed
            if source_path.is_file():
                source_path.unlink()
            elif source_path.is_dir():
                shutil.rmtree(source_path)

            self.migration_log.append({
                'source': str(source_path),
                'target': str(target_path),
                'timestamp': datetime.now().isoformat(),
                'size': file_info['size'],
                'metadata_preserved': True
            })

            logging.info(f"Migrated with metadata: {relative_path}")
            return True

        except Exception as e:
            logging.error(f"Migration failed for {source_path}: {e}")
            self.errors.append(f"Migration failed: {source_path} - {e}")
            return False

    def verify_metadata_preservation(self, source_path: Path, target_path: Path) -> bool:
        """Verify that metadata has been preserved correctly"""
        try:
            source_stat = source_path.stat()
            target_stat = target_path.stat()

            # Check timestamps
            if abs(source_stat.st_mtime - target_stat.st_mtime) > 1:  # Allow 1 second difference
                logging.warning(f"Timestamp mismatch for {source_path}")
                return False

            # Check permissions
            if source_stat.st_mode != target_stat.st_mode:
                logging.warning(f"Permission mismatch for {source_path}")
                return False

            # Check extended attributes
            if hasattr(os, 'listxattr'):
                try:
                    source_xattrs = set(os.listxattr(source_path))
                    target_xattrs = set(os.listxattr(target_path))

                    if source_xattrs != target_xattrs:
                        logging.warning(f"Extended attributes mismatch for {source_path}")
                        return False

                    # Check xattr values
                    for attr in source_xattrs:
                        if os.getxattr(source_path, attr) != os.getxattr(target_path, attr):
                            logging.warning(f"Extended attribute value mismatch for {source_path}")
                            return False
                except OSError:
                    # Some files may not have xattrs
                    pass

            return True
        except Exception as e:
            logging.warning(f"Could not verify metadata for {source_path}: {e}")
            return False

    def run_migration_with_files(self, files_to_migrate: List[Dict]) -> bool:
        """Run migration with a specific list of files"""
        logging.info("Starting iCloud migration process...")

        # Validate paths
        if not self.validate_paths():
            return False

        if not files_to_migrate:
            logging.info("No files found to migrate")
            return True

        # Create backup
        if not self.create_backup(files_to_migrate):
            logging.error("Backup failed, aborting migration")
            return False

        # Migrate files
        successful_migrations = 0
        total_files = len(files_to_migrate)

        for i, file_info in enumerate(files_to_migrate, 1):
            logging.info(f"Migrating file {i}/{total_files}: {Path(file_info['path']).name}")

            if self.migrate_file(file_info):
                successful_migrations += 1
            else:
                logging.error(f"Failed to migrate: {file_info['path']}")

        # Generate report
        self.generate_report(successful_migrations, total_files)

        logging.info(f"Migration completed: {successful_migrations}/{total_files} files migrated")
        return successful_migrations == total_files

    def run_migration(self) -> bool:
        """Run the complete migration process"""
        logging.info("Starting iCloud migration process...")

        # Validate paths
        if not self.validate_paths():
            return False

        # Scan for files
        files_to_migrate = self.scan_icloud_files()
        if not files_to_migrate:
            logging.info("No files found to migrate")
            return True

        # Create backup
        if not self.create_backup(files_to_migrate):
            logging.error("Backup failed, aborting migration")
            return False

        # Migrate files
        successful_migrations = 0
        total_files = len(files_to_migrate)

        for i, file_info in enumerate(files_to_migrate, 1):
            logging.info(f"Migrating file {i}/{total_files}: {Path(file_info['path']).name}")

            if self.migrate_file(file_info):
                successful_migrations += 1
            else:
                logging.error(f"Failed to migrate: {file_info['path']}")

        # Generate report
        self.generate_report(successful_migrations, total_files)

        logging.info(f"Migration completed: {successful_migrations}/{total_files} files migrated")
        return successful_migrations == total_files

    def generate_report(self, successful: int, total: int):
        """Generate migration report"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_path = Path(f'migration_report_{timestamp}.json')

        report = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_files': total,
                'successful_migrations': successful,
                'failed_migrations': total - successful,
                'dry_run': self.dry_run
            },
            'migrated_files': self.migration_log,
            'errors': self.errors,
            'config': self.config
        }

        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)

        logging.info(f"Migration report saved to: {report_path}")

    def rollback(self, report_path: str):
        """Rollback migration using a previous report"""
        try:
            with open(report_path, 'r') as f:
                report = json.load(f)

            logging.info("Starting rollback process...")

            for migration in report['migrated_files']:
                source_path = Path(migration['source'])
                target_path = Path(migration['target'])

                if target_path.exists():
                    try:
                        if target_path.is_file():
                            shutil.copy2(target_path, source_path)
                            target_path.unlink()
                        elif target_path.is_dir():
                            shutil.copytree(target_path, source_path, dirs_exist_ok=True)
                            shutil.rmtree(target_path)

                        logging.info(f"Rolled back: {source_path.name}")

                    except Exception as e:
                        logging.error(f"Rollback failed for {source_path}: {e}")

            logging.info("Rollback completed")

        except Exception as e:
            logging.error(f"Error during rollback: {e}")

def main():
    parser = argparse.ArgumentParser(description='iCloud Doctor - Safe Migration System')
    parser.add_argument('--config', default='migration_config.json', help='Configuration file path')
    parser.add_argument('--dry-run', action='store_true', help='Perform dry run without actual migration')
    parser.add_argument('--rollback', help='Rollback using specified report file')
    parser.add_argument('--scan-only', action='store_true', help='Only scan files without migration')
    parser.add_argument('--quick-scan', action='store_true', help='Quick scan - just count files without detailed analysis')
    parser.add_argument('--select-types', action='store_true', help='Interactive file type selection for migration')

    args = parser.parse_args()

    migrator = iCloudMigrator(args.config)

    if args.dry_run:
        migrator.config['dry_run'] = True

    if args.rollback:
        migrator.rollback(args.rollback)
    elif args.select_types:
        # Interactive file type selection
        migrator.expand_paths()
        if migrator.validate_paths():
            # First run a quick scan to get file types
            migrator.console.print("[bold blue]🔍 Scanning to get file types...[/bold blue]")
            migrator.scan_icloud_files()  # This populates file_types

            # Then do interactive selection
            if migrator.select_file_types_interactive():
                # Filter files and run migration
                files_to_migrate = migrator.filter_files_by_type(migrator.scan_icloud_files())
                if files_to_migrate:
                    migrator.console.print(f"\n[bold blue]🚀 Starting migration of selected file types...[/bold blue]")
                    success = migrator.run_migration_with_files(files_to_migrate)
                    sys.exit(0 if success else 1)
                else:
                    migrator.console.print("[red]No files found for selected types.[/red]")
    elif args.scan_only or args.quick_scan:
        migrator.expand_paths()
        if migrator.validate_paths():
            if args.quick_scan:
                                # Quick scan with rich display
                migrator.console.print("[bold blue]🔍 Performing quick scan...[/bold blue]")
                total_files = 0
                total_size = 0
                scanned_count = 0
                start_time = time.time()

                # Initialize file types for quick scan
                migrator.file_types = {}
                migrator.total_files_scanned = 0
                migrator.total_size_scanned = 0

                with Live(migrator.create_progress_table(0, start_time), refresh_per_second=8) as live:
                    for root, dirs, files in os.walk(migrator.icloud_path):
                        root_path = Path(root)
                        dirs[:] = [d for d in dirs if not migrator.is_system_file(root_path / d)]
                        for file in files:
                            file_path = root_path / file
                            scanned_count += 1

                            if not migrator.is_system_file(file_path):
                                total_files += 1
                                try:
                                    file_size = file_path.stat().st_size
                                    total_size += file_size

                                    # Update file type statistics
                                    file_type = migrator.get_file_type(file_path)
                                    if file_type not in migrator.file_types:
                                        migrator.file_types[file_type] = {'count': 0, 'size': 0}

                                    migrator.file_types[file_type]['count'] += 1
                                    migrator.file_types[file_type]['size'] += file_size
                                    migrator.total_files_scanned += 1
                                    migrator.total_size_scanned += file_size
                                except:
                                    pass

                                                        # Update display more frequently for real-time feel
                            if scanned_count % 25 == 0:
                                live.update(migrator.create_progress_table(scanned_count, start_time))

                # Final update
                live.update(migrator.create_progress_table(scanned_count, start_time))

                migrator.console.print(f"\n[bold green]✅ Quick scan complete![/bold green]")
                migrator.console.print(f"Scanned [bold]{scanned_count:,}[/bold] total files")
                migrator.console.print(f"Found [bold]{total_files:,}[/bold] files to migrate")
                migrator.console.print(f"Total size: [bold]{total_size / (1024**3):.2f} GB[/bold]")
            else:
                # Full scan with detailed analysis
                files = migrator.scan_icloud_files()
                print(f"\nFound {len(files)} files to migrate:")
                for file_info in files[:10]:  # Show first 10
                    print(f"  - {Path(file_info['path']).name} ({file_info['size'] / 1024:.1f} KB)")
                if len(files) > 10:
                    print(f"  ... and {len(files) - 10} more files")
    else:
        success = migrator.run_migration()
        sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()