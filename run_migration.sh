#!/bin/bash

# iCloud Doctor - Migration Runner Script
# This script sets up and runs the iCloud migration system

set -e  # Exit on any error

echo "=== iCloud Doctor Migration System ==="
echo ""

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not installed."
    echo "Please install Python 3 and try again."
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "icloud_env" ]; then
    echo "Creating virtual environment..."
    python3 -m venv icloud_env
fi

# Activate virtual environment
echo "Activating virtual environment..."
source icloud_env/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Create logs directory
mkdir -p logs

# Check if external drive is mounted
EXTERNAL_PATH="/Volumes/SSK SSD"
if [ ! -d "$EXTERNAL_PATH" ]; then
    echo "Warning: External drive not found at $EXTERNAL_PATH"
    echo "Please ensure your external drive is mounted and try again."
    echo "You can modify the path in migration_config.json if needed."
    exit 1
fi

echo ""
echo "=== Migration System Ready ==="
echo ""
echo "Available commands:"
echo "1. Scan files only:     python icloud_migrator.py --scan-only"
echo "2. Dry run (test):      python icloud_migrator.py --dry-run"
echo "3. Actual migration:    python icloud_migrator.py"
echo "4. Analyze files:       python file_analyzer.py \"~/Library/Mobile Documents/com~apple~CloudDocs\""
echo "5. Rollback:            python icloud_migrator.py --rollback <report_file>"
echo ""
echo "Recommended first step: python icloud_migrator.py --scan-only"
echo ""

# Ask user what they want to do
read -p "What would you like to do? (1-5, or press Enter to exit): " choice

case $choice in
    1)
        echo "Running file scan..."
        python icloud_migrator.py --scan-only
        ;;
    2)
        echo "Running dry run..."
        python icloud_migrator.py --dry-run
        ;;
    3)
        echo "WARNING: This will perform actual migration!"
        read -p "Are you sure you want to proceed? (yes/no): " confirm
        if [ "$confirm" = "yes" ]; then
            echo "Running actual migration..."
            python icloud_migrator.py
        else
            echo "Migration cancelled."
        fi
        ;;
    4)
        echo "Running file analysis..."
        python file_analyzer.py "~/Library/Mobile Documents/com~apple~CloudDocs"
        ;;
    5)
        read -p "Enter the report file path: " report_file
        echo "Running rollback..."
        python icloud_migrator.py --rollback "$report_file"
        ;;
    *)
        echo "Exiting..."
        ;;
esac

echo ""
echo "Migration system completed."