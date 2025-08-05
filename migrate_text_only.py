#!/usr/bin/env python3
"""
Efficient Text File Migration Script
Downloads files in batches and migrates them efficiently
"""

import os
import sys
import shutil
import logging
import time
from pathlib import Path
from datetime import datetime
import subprocess
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.table import Table

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('text_migration.log'),
        logging.StreamHandler()
    ]
)

class EfficientTextMigrator:
    def __init__(self):
        self.icloud_path = Path("~/Library/Mobile Documents/com~apple~CloudDocs").expanduser()
        self.external_path = Path("/Volumes/SSK SSD/iCloud_Storage")
        self.backup_path = Path("/Volumes/SSK SSD/iCloud_Backup")

        # Text file extensions
        self.text_extensions = {
            '.txt', '.md', '.py', '.js', '.html', '.css', '.json', '.xml',
            '.csv', '.log', '.ini', '.cfg', '.conf', '.sh', '.bash', '.zsh',
            '.sql', '.r', '.m', '.pl', '.rb', '.php', '.java', '.cpp', '.c',
            '.h', '.hpp', '.cs', '.go', '.rs', '.swift', '.kt', '.scala',
            '.clj', '.hs', '.ml', '.fs', '.dart', '.ts', '.jsx', '.tsx',
            '.vue', '.svelte', '.elm', '.cl', '.lisp', '.scm', '.rkt'
        }

        self.migrated_count = 0
        self.failed_count = 0
        self.downloaded_count = 0

        # Rich console
        self.console = Console()

    def is_text_file(self, file_path: Path) -> bool:
        """Check if file is a text file based on extension"""
        return file_path.suffix.lower() in self.text_extensions

    def is_file_accessible(self, file_path: Path) -> bool:
        """Check if file is accessible without downloading"""
        try:
            if not file_path.exists():
                return False

            stat = file_path.stat()
            if stat.st_size == 0:
                return False

            # Try to read first byte
            with open(file_path, 'rb') as f:
                f.read(1)
            return True
        except (OSError, IOError):
            return False

    def download_files_batch(self, file_paths: list, batch_size: int = 5) -> list:
        """Download files in batches to keep them downloaded"""
        downloaded_files = []

        self.console.print(f"[yellow]📥 Downloading {len(file_paths)} files in batches of {batch_size}...[/yellow]")

        for i in range(0, len(file_paths), batch_size):
            batch = file_paths[i:i + batch_size]
            self.console.print(f"[cyan]Processing batch {i//batch_size + 1}/{(len(file_paths) + batch_size - 1)//batch_size}[/cyan]")

            # Download batch
            for file_path in batch:
                if self.download_single_file(file_path):
                    downloaded_files.append(file_path)
                    self.downloaded_count += 1

            # Small delay between batches
            time.sleep(1)

        return downloaded_files

    def download_single_file(self, file_path: Path) -> bool:
        """Download a single file efficiently"""
        try:
            if self.is_file_accessible(file_path):
                return True

            self.console.print(f"[yellow]📥 Downloading: {file_path.name}[/yellow]")

            # Method 1: Try to trigger download by accessing
            try:
                # Touch the file to trigger download
                subprocess.run(['touch', str(file_path)], capture_output=True, text=True, timeout=3)
            except:
                pass

            # Method 2: Remove downloading attribute if it exists
            try:
                subprocess.run([
                    'xattr', '-d', 'com.apple.icloud.downloading', str(file_path)
                ], capture_output=True, text=True, timeout=3)
            except:
                pass

            # Wait for download with shorter timeout
            timeout = 10
            start_time = time.time()

            while time.time() - start_time < timeout:
                if self.is_file_accessible(file_path):
                    self.console.print(f"[green]✅ Downloaded: {file_path.name}[/green]")
                    return True
                time.sleep(0.5)

            self.console.print(f"[red]⏰ Download timeout: {file_path.name}[/red]")
            return False

        except Exception as e:
            self.console.print(f"[red]❌ Download error: {file_path.name} - {e}[/red]")
            return False

    def migrate_text_file(self, file_path: Path) -> bool:
        """Migrate a single text file (assumes already downloaded)"""
        try:
            # Create target path
            relative_path = file_path.relative_to(self.icloud_path)
            target_path = self.external_path / relative_path

            # Create target directory
            target_path.parent.mkdir(parents=True, exist_ok=True)

            # Copy file with metadata
            shutil.copy2(file_path, target_path)

            # Verify copy
            if target_path.exists() and target_path.stat().st_size == file_path.stat().st_size:
                # Remove original
                file_path.unlink()
                self.console.print(f"[green]📁 Migrated: {relative_path}[/green]")
                return True
            else:
                self.console.print(f"[red]❌ Copy verification failed: {relative_path}[/red]")
                return False

        except Exception as e:
            self.console.print(f"[red]❌ Migration failed for {file_path.name}: {e}[/red]")
            return False

    def find_and_migrate_text_files(self):
        """Find and migrate all text files efficiently"""
        self.console.print("[bold blue]🚀 Starting Efficient Text File Migration[/bold blue]")
        self.console.print(f"[cyan]Source:[/cyan] {self.icloud_path}")
        self.console.print(f"[cyan]Target:[/cyan] {self.external_path}")

        # Validate paths
        if not self.icloud_path.exists():
            self.console.print(f"[red]❌ iCloud path does not exist: {self.icloud_path}[/red]")
            return

        if not self.external_path.exists():
            self.console.print(f"[yellow]📁 Creating external path: {self.external_path}[/yellow]")
            self.external_path.mkdir(parents=True, exist_ok=True)

        # Find text files
        self.console.print("[yellow]🔍 Scanning for text files...[/yellow]")
        text_files = []
        for root, dirs, files in os.walk(self.icloud_path):
            root_path = Path(root)

            # Skip system directories
            if any(system_dir in root for system_dir in ['.Trashes', '.Spotlight-V100', '.fseventsd']):
                continue

            for file in files:
                file_path = root_path / file
                if self.is_text_file(file_path):
                    text_files.append(file_path)

        self.console.print(f"[green]✅ Found {len(text_files):,} text files to migrate[/green]")

        # Limit for testing - remove this line for full migration
        text_files = text_files[:20]  # Only process first 20 files for testing
        self.console.print(f"[yellow]⚠️  Testing mode: Only processing first 20 files[/yellow]")

        # Step 1: Download all files first
        self.console.print("\n[bold blue]📥 Phase 1: Downloading Files[/bold blue]")
        downloaded_files = self.download_files_batch(text_files, batch_size=5)

        self.console.print(f"[green]✅ Downloaded {len(downloaded_files)}/{len(text_files)} files[/green]")

        # Step 2: Migrate downloaded files
        self.console.print("\n[bold blue]📁 Phase 2: Migrating Files[/bold blue]")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=self.console
        ) as progress:

            task = progress.add_task("Migrating downloaded files...", total=len(downloaded_files))

            for i, file_path in enumerate(downloaded_files, 1):
                progress.update(task, description=f"Migrating {file_path.name}")

                if self.migrate_text_file(file_path):
                    self.migrated_count += 1
                else:
                    self.failed_count += 1

                progress.advance(task)

        # Summary table
        self.console.print("\n[bold blue]📊 Migration Summary[/bold blue]")
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Metric", style="cyan")
        table.add_column("Count", justify="right", style="green")

        table.add_row("Total Files Found", f"{len(text_files):,}")
        table.add_row("Successfully Downloaded", f"{len(downloaded_files):,}")
        table.add_row("Successfully Migrated", f"{self.migrated_count:,}")
        table.add_row("Failed Migrations", f"{self.failed_count:,}")

        self.console.print(table)

def main():
    migrator = EfficientTextMigrator()
    migrator.find_and_migrate_text_files()

if __name__ == "__main__":
    main()