# Audio Sync Timestamp

A Python script that automatically syncs WAV file names with the nearest (older) photo based on timestamps. Perfect for field work where you need to annotate photos with voice memos that can be easily linked in Lightroom.

## Problem Solved

When doing field work, especially in wilderness areas, it's often impractical to jot down notes about photos on paper. This script solves the problem by automatically linking your voice memos to your photos based on timestamps, making them easily accessible in Lightroom as sidecar files.

## Features

- **Automatic timestamp matching**: Finds the nearest photo taken before each audio recording
- **Multiple photo formats**: Supports NEF, TIFF, TIF, JPG, JPEG, CR2, ARW, DNG, RAF, ORF
- **Safety features**: Dry-run mode, backup creation, detailed logging
- **Flexible configuration**: Customizable time windows, separate directories for photos and audio
- **Comprehensive logging**: Detailed output and log file creation

## Installation

### From Source
1. Clone or download this repository
2. Ensure you have Python 3.8+ installed
3. Install the package:
   ```bash
   pip3 install .
   ```
4. No additional dependencies required (uses only Python standard library)

### Development Installation
```bash
git clone <repository-url>
cd audio-sync-timestamp
pip3 install -e .[dev]
```

## Development

### Building the Package

To build the Python wheel package:

```bash
# Install build tools
pip3 install build

# Build wheel
python3 -m build --wheel

# Build source distribution
python3 -m build --sdist

# Build both wheel and source distribution
python3 -m build

# Clean build artifacts (manual)
rm -rf build/ dist/ *.egg-info/
```

### Testing

The project includes comprehensive unit tests following Python best practices:

```bash
# Run all tests with verbose output
python3 -m unittest test_audio_sync_timestamp -v

# Run tests with pytest (if installed)
pytest test_audio_sync_timestamp.py -v

# Run specific test class
python3 -m unittest test_audio_sync_timestamp.TestAudioSyncTimestamp -v

# Run specific test method
python3 -m unittest test_audio_sync_timestamp.TestAudioSyncTimestamp.test_find_nearest_older_photo_binary_search -v
```

### Test Coverage

The test suite covers:
- **File Operations**: Extension filtering, timestamp extraction, backup functionality
- **Algorithm Testing**: Binary search photo matching, time difference calculations
- **Edge Cases**: Empty directories, no matching photos, files with existing photo names
- **Integration Tests**: Complete workflow from file scanning to matching
- **Error Handling**: Nonexistent files, invalid timestamps

All tests use temporary directories and clean up after themselves, ensuring no side effects on your system.

## Usage

### Command Line Interface

Once installed, you can use the `audio-sync-timestamp` command:

```bash
# Sync files in current directory
audio-sync-timestamp

# Specify different directories for photos and audio
audio-sync-timestamp --photo-dir /path/to/photos --audio-dir /path/to/audio

# Dry run to see what would be done without actually renaming
audio-sync-timestamp --dry-run

# Create backups in specified directory before renaming
audio-sync-timestamp --backup /path/to/backup/directory
```

### Python Module

You can also use it as a Python module:

```python
from audio_sync_timestamp import AudioSyncTimestamp

# Create sync instance
sync = AudioSyncTimestamp(
    photo_dir="/path/to/photos",
    audio_dir="/path/to/audio",
    max_diff_seconds=3600
)

# Run sync
sync.sync_audio_files(dry_run=True, skip_named=True)
```

### Advanced Options

```bash
# Set maximum time difference to 30 minutes (1800 seconds)
audio-sync-timestamp --max-diff 1800

# Verbose output for debugging
audio-sync-timestamp --verbose

# Skip audio files that already have photo names
audio-sync-timestamp --skip-named

# Combine multiple options
audio-sync-timestamp --photo-dir /photos --audio-dir /audio --dry-run --max-diff 1800 --verbose --skip-named
```

### Command Line Options

- `--photo-dir DIR`: Directory containing photos (default: current directory)
- `--audio-dir DIR`: Directory containing WAV files (default: same as photo directory)
- `--dry-run`: Show what would be done without actually renaming files
- `--backup DIR`: Create backup copies in specified directory before renaming
- `--max-diff SECONDS`: Maximum time difference to consider a match (default: 3600 seconds = 1 hour)
- `--skip-named`: Skip audio files that already have photo names
- `--verbose`: Show detailed output
- `--help`: Show help message

## How It Works

1. **File Discovery**: Scans specified directories for photo and audio files
2. **Timestamp Extraction**: Gets timestamps from filesystem modification times
3. **Matching Algorithm**: For each audio file, finds the nearest photo taken before it
4. **Renaming**: Renames audio files to match photo names (keeping audio extension)

### Example

If you have:
- Photo: `DSC_1234.NEF` (taken at 14:30:00)
- Audio: `REC_001.WAV` (recorded at 14:32:15)

The script will rename `REC_001.WAV` to `DSC_1234.WAV`, making it easy to link in Lightroom.

## Safety Features

- **Dry-run mode**: Test the script without making changes
- **Backup creation**: Option to create backup copies in a specified directory before renaming
- **Conflict detection**: Won't overwrite existing files
- **Detailed logging**: All operations logged to `audio_sync.log`
- **Error handling**: Graceful handling of file access issues

## Supported Formats

### Photo Formats
- NEF (Nikon)
- TIFF/TIF
- JPG/JPEG
- CR2 (Canon)
- ARW (Sony)
- DNG (Adobe)
- RAF (Fujifilm)
- ORF (Olympus)

### Audio Formats
- WAV/WAVE

## Lightroom Integration

Once the audio files are renamed to match photo names, they will automatically appear as sidecar files in Lightroom. You can then:

1. Click on any photo in Lightroom
2. Look for the audio file in the sidecar panel
3. Play the voice memo directly from Lightroom

## Troubleshooting

### Common Issues

1. **No matches found**: 
   - Check that photos and audio files have valid timestamps
   - Increase the `--max-diff` value if photos and audio are far apart in time
   - Ensure files are in the correct directories

2. **Permission errors**:
   - Make sure you have read/write permissions for the directories
   - Try running with elevated permissions if needed

3. **Files not found**:
   - Verify the directory paths are correct
   - Check that files have supported extensions

### Log Files

The script creates `audio_sync.log` with detailed information about:
- Files found and processed
- Timestamp extraction results
- Matching decisions
- Renaming operations
- Any errors encountered

## Example Workflow

1. **In the field**: Take photos and record voice memos
2. **Back at base**: Transfer both to your computer
3. **Run the script**: 
   ```bash
   audio-sync-timestamp --photo-dir /path/to/photos --audio-dir /path/to/audio --dry-run
   ```
4. **Review results**: Check the dry-run output
5. **Execute sync**: 
   ```bash
   audio-sync-timestamp --photo-dir /path/to/photos --audio-dir /path/to/audio --backup /path/to/backup
   ```
6. **Import to Lightroom**: Audio files will appear as sidecar files

## Contributing

Feel free to submit issues, feature requests, or pull requests to improve this tool for the field work community.

## License

This project is open source. See the LICENSE file for details. 