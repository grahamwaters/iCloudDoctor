#!/bin/bash

# iCloud Doctor - GitHub Publisher
# This script helps you publish the repository to GitHub

echo "🚀 Publishing iCloud Doctor to GitHub..."
echo ""

# Check if git is configured
if ! git config user.name > /dev/null 2>&1; then
    echo "❌ Git user name not configured. Please run:"
    echo "   git config --global user.name 'Your Name'"
    echo "   git config --global user.email 'your.email@example.com'"
    exit 1
fi

if ! git config user.email > /dev/null 2>&1; then
    echo "❌ Git user email not configured. Please run:"
    echo "   git config --global user.email 'your.email@example.com'"
    exit 1
fi

echo "✅ Git configuration verified"
echo ""

# Show current status
echo "📋 Current repository status:"
git status --short
echo ""

# Show what will be committed
echo "📦 Files to be published:"
git ls-files
echo ""

echo "🔗 To publish to GitHub:"
echo ""
echo "1. Create a new repository on GitHub:"
echo "   - Go to https://github.com/new"
echo "   - Repository name: icloud-doctor"
echo "   - Description: Safe iCloud Drive migration system with metadata preservation"
echo "   - Make it Public or Private (your choice)"
echo "   - Don't initialize with README (we already have one)"
echo ""
echo "2. After creating the repository, run these commands:"
echo ""
echo "   git remote add origin https://github.com/YOUR_USERNAME/icloud-doctor.git"
echo "   git push -u origin main"
echo ""
echo "3. Optional: Add topics to your repository:"
echo "   - icloud"
echo "   - migration"
echo "   - python"
echo "   - macos"
echo "   - file-management"
echo "   - backup"
echo ""
echo "4. Update the README.md with your actual GitHub username"
echo ""

# Check if remote is already configured
if git remote get-url origin > /dev/null 2>&1; then
    echo "🌐 Remote origin is already configured:"
    git remote get-url origin
    echo ""
    echo "To push to GitHub:"
    echo "   git push -u origin main"
else
    echo "🌐 No remote origin configured yet"
fi

echo ""
echo "📝 Repository Summary:"
echo "   - Main migration system: icloud_migrator.py"
echo "   - Efficient text migrator: migrate_text_only.py"
echo "   - File analysis tool: file_analyzer.py"
echo "   - Shell launcher: run_migration.sh"
echo "   - Configuration: migration_config.json"
echo "   - Documentation: README.md, CONTRIBUTING.md"
echo "   - License: MIT (LICENSE)"
echo ""
echo "🎉 Ready to publish! Follow the steps above to create your GitHub repository." 