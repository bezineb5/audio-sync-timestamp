#!/usr/bin/env python3
"""
Command-line interface for audio-photo timestamp synchronization.

This module provides the CLI functionality for the audio-sync-timestamp tool.
"""

import argparse
import logging
import sys
from pathlib import Path

from .core import AudioSyncTimestamp, PHOTO_EXTENSIONS, AUDIO_EXTENSIONS


def setup_logging(verbose: bool = False, audio_dir: Path = Path(".")) -> None:
    """Setup logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO

    # Use audio directory for log file
    log_file = audio_dir / "audio_sync.log"

    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file),
        ],
    )


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Sync WAV file names with nearest older photo timestamps",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
This script automatically renames WAV files to match the nearest (older) photo file
based on timestamps. This is useful for field work where you need to annotate photos
with voice memos that can be easily linked in Lightroom.

The CSV mapping file (when using --csv) contains a record of all renamed files
with old names, new names, and status for easy tracking and reference.

Supported photo formats: {', '.join(ext.upper() for ext in PHOTO_EXTENSIONS)}
Supported audio formats: {', '.join(ext.upper() for ext in AUDIO_EXTENSIONS)}
        """,
    )

    parser.add_argument(
        "--photo-dir",
        default=".",
        help="Directory containing photos (default: current directory)",
        required=True,
    )
    parser.add_argument(
        "--audio-dir",
        help="Directory containing WAV files (default: same as photo directory)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without actually renaming files",
    )
    parser.add_argument(
        "--backup",
        metavar="DIR",
        help="Create backup copies in specified directory before renaming",
    )
    parser.add_argument(
        "--max-diff",
        type=int,
        default=3600,
        help="Maximum time difference to consider a match in seconds (default: 3600)",
    )
    parser.add_argument(
        "--skip-named",
        action="store_true",
        help="Skip audio files that already have photo names",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show detailed output",
    )
    parser.add_argument(
        "--csv",
        action="store_true",
        help="Write CSV file with mapping of old names to new names",
    )

    return parser.parse_args()


def main() -> int:
    """Main CLI function"""
    args = parse_arguments()

    # Determine audio directory
    from pathlib import Path

    audio_dir = Path(args.audio_dir) if args.audio_dir else Path(args.photo_dir)

    # Setup logging
    setup_logging(args.verbose, audio_dir)

    try:
        # Create sync instance
        sync = AudioSyncTimestamp(
            photo_dir=Path(args.photo_dir),
            audio_dir=audio_dir,
            max_diff_seconds=args.max_diff,
        )

        # Run sync
        sync.sync_audio_files(
            dry_run=args.dry_run,
            backup_dir=Path(args.backup) if args.backup else None,
            skip_named=args.skip_named,
            write_csv=args.csv,
        )

        return 0

    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nOperation cancelled by user", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback

            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
