# iCloud Doctor - Safe Migration System

A powerful Python-based system for safely migrating non-system files from iCloud Drive to external storage while preserving metadata and directory structure.

## 🚀 Features

- **Smart File Detection**: Automatically identifies and excludes system/app-specific files
- **Metadata Preservation**: Maintains timestamps, permissions, extended attributes, and symbolic links
- **Batch Download**: Efficiently downloads iCloud files in batches before migration
- **Rich Progress Monitoring**: Real-time progress display with file type categorization
- **File Type Selection**: Choose specific file types to migrate (Text, Images, Videos, etc.)
- **Safety Features**: Automatic backups, checksum verification, and rollback capability
- **Dry Run Mode**: Test migrations without actually moving files
- **Comprehensive Logging**: Detailed logs for audit trails and troubleshooting

## 📋 Requirements

- macOS (for iCloud Drive integration)
- Python 3.7+
- External storage device (recommended)

## 🛠️ Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/icloud-doctor.git
   cd icloud-doctor
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure paths** (optional):
   Edit `migration_config.json` to customize paths and settings.

## 🎯 Quick Start

### Basic Usage

```bash
# Quick scan to see what files are available
python3 icloud_migrator.py --quick-scan

# Select specific file types to migrate
python3 icloud_migrator.py --select-types

# Run a dry-run (test without moving files)
python3 icloud_migrator.py --dry-run

# Migrate text files only (efficient batch download)
python3 migrate_text_only.py
```

### Using the Shell Script

```bash
# Make executable and run
chmod +x run_migration.sh
./run_migration.sh
```

## 📁 File Structure

```
icloud-doctor/
├── icloud_migrator.py      # Main migration system
├── migrate_text_only.py     # Efficient text file migrator
├── file_analyzer.py         # File analysis utilities
├── migration_config.json    # Configuration settings
├── requirements.txt         # Python dependencies
├── run_migration.sh        # Shell script launcher
├── setup.py               # Package installation
└── README.md              # This file
```

## ⚙️ Configuration

The system uses `migration_config.json` for configuration:

```json
{
  "icloud_path": "~/Library/Mobile Documents/com~apple~CloudDocs",
  "external_path": "/Volumes/SSK SSD/iCloud_Storage",
  "backup_path": "/Volumes/SSK SSD/iCloud_Backup",
  "dry_run": true,
  "max_file_size_gb": 10,
  "verify_checksums": true,
  "create_backup": true,
  "metadata_preservation": {
    "preserve_timestamps": true,
    "preserve_permissions": true,
    "preserve_extended_attributes": true,
    "preserve_symbolic_links": true,
    "verify_metadata_after_copy": true
  }
}
```

## 🔧 Usage Examples

### 1. Scan and Analyze

```bash
# Quick scan with file type breakdown
python3 icloud_migrator.py --quick-scan

# Full scan with checksums
python3 icloud_migrator.py --scan
```

### 2. Select File Types

```bash
# Interactive file type selection
python3 icloud_migrator.py --select-types
```

### 3. Efficient Text Migration

```bash
# Migrate only text files with batch download
python3 migrate_text_only.py
```

### 4. Dry Run Testing

```bash
# Test migration without moving files
python3 icloud_migrator.py --dry-run
```

## 🛡️ Safety Features

- **Automatic Backups**: Creates backups before migration
- **Checksum Verification**: Ensures file integrity
- **Metadata Preservation**: Maintains all file attributes
- **Rollback Capability**: Restore from backups if needed
- **System File Exclusion**: Prevents accidental system file migration

## 📊 Progress Monitoring

The system provides rich, real-time progress monitoring:

- File type categorization and statistics
- Download progress for iCloud files
- Migration progress with speed and ETA
- Detailed success/failure reporting

## 🔍 File Analysis

Use the file analyzer for detailed insights:

```bash
python3 file_analyzer.py
```

Features:
- File type breakdown
- Large file identification
- Duplicate detection
- Problem file reporting

## 🚨 Important Notes

1. **Backup First**: Always ensure you have backups before migration
2. **External Storage**: Ensure your external drive has sufficient space
3. **iCloud Sync**: Be aware of iCloud sync behavior during migration
4. **Testing**: Use dry-run mode to test before actual migration

## 🐛 Troubleshooting

### Common Issues

1. **Permission Errors**: Ensure write access to external drive
2. **Download Timeouts**: Some files may take longer to download from iCloud
3. **Space Issues**: Check available space on external drive
4. **Sync Conflicts**: Avoid migrating files currently being synced

### Logs

Check the log files for detailed error information:
- `migration.log` - Main migration logs
- `text_migration.log` - Text file migration logs

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## ⚠️ Disclaimer

This tool is provided as-is. Always backup your data before using any migration tool. The authors are not responsible for data loss.

## 🆘 Support

- Create an issue for bug reports
- Check the troubleshooting section
- Review the logs for error details

---

**Made with ❤️ for safe iCloud migrations**