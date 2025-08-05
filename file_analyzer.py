#!/usr/bin/env python3
"""
File Analyzer for iCloud Migration
Analyzes files to determine what should be migrated
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Set
import mimetypes

class FileAnalyzer:
    def __init__(self):
        self.file_types = {}
        self.large_files = []
        self.duplicate_files = []
        self.problematic_files = []

    def analyze_directory(self, directory: Path) -> Dict:
        """Analyze a directory for migration planning"""
        analysis = {
            'total_files': 0,
            'total_size': 0,
            'file_types': {},
            'large_files': [],
            'duplicates': [],
            'problems': []
        }

        file_hashes = {}

        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = Path(root) / file

                try:
                    stat = file_path.stat()
                    file_size = stat.st_size

                    analysis['total_files'] += 1
                    analysis['total_size'] += file_size

                    # Analyze file type
                    mime_type, _ = mimetypes.guess_type(str(file_path))
                    if mime_type:
                        file_type = mime_type.split('/')[0]
                        analysis['file_types'][file_type] = analysis['file_types'].get(file_type, 0) + 1

                    # Check for large files
                    if file_size > 100 * 1024 * 1024:  # 100MB
                        analysis['large_files'].append({
                            'path': str(file_path),
                            'size': file_size,
                            'size_mb': file_size / (1024 * 1024)
                        })

                    # Check for duplicates (simplified)
                    file_hash = self._quick_hash(file_path)
                    if file_hash in file_hashes:
                        analysis['duplicates'].append({
                            'original': file_hashes[file_hash],
                            'duplicate': str(file_path)
                        })
                    else:
                        file_hashes[file_hash] = str(file_path)

                except Exception as e:
                    analysis['problems'].append({
                        'path': str(file_path),
                        'error': str(e)
                    })

        return analysis

    def _quick_hash(self, file_path: Path) -> str:
        """Generate a quick hash for duplicate detection"""
        try:
            stat = file_path.stat()
            return f"{stat.st_size}_{stat.st_mtime}"
        except:
            return str(file_path)

    def generate_analysis_report(self, analysis: Dict, output_path: str):
        """Generate a detailed analysis report"""
        report = {
            'summary': {
                'total_files': analysis['total_files'],
                'total_size_gb': analysis['total_size'] / (1024**3),
                'unique_file_types': len(analysis['file_types']),
                'large_files_count': len(analysis['large_files']),
                'duplicates_count': len(analysis['duplicates']),
                'problems_count': len(analysis['problems'])
            },
            'file_types': analysis['file_types'],
            'large_files': analysis['large_files'][:20],  # Top 20
            'duplicates': analysis['duplicates'][:20],     # Top 20
            'problems': analysis['problems']
        }

        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)

        print(f"Analysis report saved to: {output_path}")
        print(f"Total files: {analysis['total_files']:,}")
        print(f"Total size: {analysis['total_size'] / (1024**3):.2f} GB")
        print(f"Large files: {len(analysis['large_files'])}")
        print(f"Duplicates: {len(analysis['duplicates'])}")
        print(f"Problems: {len(analysis['problems'])}")

def main():
    import argparse

    parser = argparse.ArgumentParser(description='Analyze iCloud files for migration')
    parser.add_argument('directory', help='Directory to analyze')
    parser.add_argument('--output', default='analysis_report.json', help='Output report file')

    args = parser.parse_args()

    analyzer = FileAnalyzer()
    directory = Path(args.directory)

    if not directory.exists():
        print(f"Directory does not exist: {directory}")
        return

    print(f"Analyzing directory: {directory}")
    analysis = analyzer.analyze_directory(directory)
    analyzer.generate_analysis_report(analysis, args.output)

if __name__ == "__main__":
    main()