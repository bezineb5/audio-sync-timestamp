#!/usr/bin/env python3
"""
Core functionality for audio-photo timestamp synchronization.

This module contains the main AudioSyncTimestamp class and related utilities
for syncing WAV file names with the nearest photo based on timestamps.
"""

import shutil
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Tuple, Optional, Dict

# Configure logging
logger = logging.getLogger(__name__)

# Supported file extensions
PHOTO_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".nef",
    ".tiff",
    ".tif",
    ".cr2",
    ".arw",
    ".dng",
    ".raf",
    ".orf",
}
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a"}


class AudioSyncTimestamp:
    """Main class for syncing audio files with photos based on timestamps"""

    def __init__(
        self,
        photo_dir: Path = Path("."),
        audio_dir: Path = Path("."),
        max_diff_seconds: int = 3600,
    ):
        """Initialize the sync instance"""
        self.photo_dir = photo_dir
        self.audio_dir = audio_dir
        self.max_diff_seconds = max_diff_seconds

        # Validate directories
        if not self.photo_dir.exists():
            raise ValueError(f"Photo directory does not exist: {self.photo_dir}")
        if not self.audio_dir.exists():
            raise ValueError(f"Audio directory does not exist: {self.audio_dir}")

    def get_file_timestamp(self, file_path: Path) -> Optional[datetime]:
        """Get the timestamp of a file from filesystem modification time"""
        try:
            return datetime.fromtimestamp(file_path.stat().st_mtime)
        except (OSError, ValueError) as e:
            logger.warning(f"Could not get timestamp for {file_path}: {e}")
            return None

    def _filter_files_by_extension(
        self, directory: Path, extensions: set[str]
    ) -> List[Path]:
        """Filter files by extension using a single glob operation"""
        return [
            file_path
            for file_path in directory.rglob("*")
            if file_path.is_file() and file_path.suffix.lower() in extensions
        ]

    def scan_files(self) -> Tuple[List[Path], List[Path]]:
        """Scan directories for photo and audio files"""
        photos = self._filter_files_by_extension(self.photo_dir, PHOTO_EXTENSIONS)
        audio_files = self._filter_files_by_extension(self.audio_dir, AUDIO_EXTENSIONS)
        return photos, audio_files

    def create_timestamp_list(self, files: List[Path]) -> List[Tuple[datetime, Path]]:
        """Create a list of (timestamp, file_path) tuples"""
        return [
            (timestamp, file_path)
            for file_path in files
            if (
                timestamp := self.get_file_timestamp(file_path)
            )  # Use walrus operator to get timestamp and skip if None
        ]

    def find_nearest_older_photo(
        self, audio_timestamp: datetime, sorted_photos: List[Tuple[datetime, Path]]
    ) -> Optional[Tuple[Path, timedelta]]:
        """Find the nearest photo that was taken before the audio timestamp using binary search"""
        logger.debug(f"Looking for photos before {audio_timestamp}")

        if not sorted_photos:
            logger.debug("No photos available")
            return None

        # Binary search to find the latest photo <= audio_timestamp
        left, right = 0, len(sorted_photos) - 1
        best_index = -1

        while left <= right:
            mid = (left + right) // 2
            photo_timestamp, photo_path = sorted_photos[mid]

            logger.debug(
                f"  Binary search: checking photo {photo_path.name} at {photo_timestamp}"
            )

            if photo_timestamp <= audio_timestamp:
                # This photo is valid, but there might be a later one
                best_index = mid
                left = mid + 1
                logger.debug(f"    Photo is valid, continuing search")
            else:
                # This photo is too new, search earlier
                right = mid - 1
                logger.debug(f"    Photo is too new, searching earlier")

        if best_index != -1:
            photo_timestamp, photo_path = sorted_photos[best_index]
            diff = audio_timestamp - photo_timestamp

            # Check if within max time difference
            if diff <= timedelta(seconds=self.max_diff_seconds):
                logger.debug(
                    f"Found nearest older photo: {photo_path.name} (diff: {diff})"
                )
                return photo_path, diff
            else:
                logger.debug(
                    f"    Photo too old, diff: {diff} > {self.max_diff_seconds}s"
                )

        logger.debug("No suitable older photo found")
        return None

    def has_photo_name(self, audio_path: Path, photo_stems: set[str]) -> bool:
        """Check if audio file already has a photo name"""
        audio_stem = audio_path.stem
        return audio_stem in photo_stems

    def generate_new_audio_name(self, photo_path: Path, audio_path: Path) -> str:
        """Generate new name for audio file based on photo name"""
        # Get photo name without extension
        photo_stem = photo_path.stem

        # Keep original audio extension
        audio_ext = audio_path.suffix

        return f"{photo_stem}{audio_ext}"

    def backup_file(self, file_path: Path, backup_dir: Path) -> Path:
        """Create a backup of the file in the specified backup directory"""
        # Create backup directory if it doesn't exist
        backup_dir.mkdir(parents=True, exist_ok=True)

        # Create backup path in the backup directory
        backup_path = backup_dir / file_path.name
        shutil.copy2(file_path, backup_path)
        logger.info(f"Created backup: {backup_path}")
        return backup_path

    def write_mapping_csv(self, sync_results: Dict[str, str], output_dir: Path) -> Path:
        """Write a CSV file with the mapping of old names to new names"""
        import csv
        from datetime import datetime

        # Create CSV filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_file = output_dir / f"audio_sync_mapping_{timestamp}.csv"

        with open(csv_file, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["Old Name", "New Name", "Status"])

            for old_path, new_path in sync_results.items():
                old_name = Path(old_path).name
                new_name = Path(new_path).name
                writer.writerow([old_name, new_name, "Renamed"])

        logger.info(f"Mapping CSV written to: {csv_file}")
        return csv_file

    def sync_audio_files(
        self,
        dry_run: bool = False,
        backup_dir: Optional[Path] = None,
        skip_named: bool = False,
        write_csv: bool = False,
    ) -> Dict[str, str]:
        """Main function to sync audio files with photos"""
        logger.info("Starting audio-photo sync process...")

        # Scan for files
        photos, audio_files = self.scan_files()

        if not photos:
            logger.error("No photo files found!")
            return {}

        if not audio_files:
            logger.error("No audio files found!")
            return {}

        # Create timestamp lists
        photo_timestamps = self.create_timestamp_list(photos)
        audio_timestamps = self.create_timestamp_list(audio_files)

        if not photo_timestamps:
            logger.error("No valid photo timestamps found!")
            return {}

        if not audio_timestamps:
            logger.error("No valid audio timestamps found!")
            return {}

        # Sort photos by timestamp once for efficient lookup
        sorted_photos = sorted(photo_timestamps, key=lambda x: x[0])

        # Create set of photo stems for quick lookup if skipping named files
        photo_stems = set()
        if skip_named:
            photo_stems = {photo_path.stem for _, photo_path in photo_timestamps}

        sync_results = {}
        matched_count = 0
        unmatched_count = 0
        skipped_count = 0

        for audio_timestamp, audio_path in audio_timestamps:
            logger.info(f"Processing audio file: {audio_path.name}")

            # Skip audio files that already have photo names if requested
            if skip_named and self.has_photo_name(audio_path, photo_stems):
                logger.info(f"  Skipping {audio_path.name} - already has photo name")
                skipped_count += 1
                continue

            # Find nearest older photo
            match_result = self.find_nearest_older_photo(audio_timestamp, sorted_photos)

            if match_result:
                photo_path, time_diff = match_result
                new_name = self.generate_new_audio_name(photo_path, audio_path)
                new_path = audio_path.parent / new_name

                logger.info(
                    f"  Matched with: {photo_path.name} (time diff: {time_diff})"
                )
                logger.info(f"  Would rename to: {new_name}")

                if not dry_run:
                    # Create backup if requested
                    if backup_dir:
                        self.backup_file(audio_path, backup_dir)

                    # Rename the file
                    try:
                        audio_path.rename(new_path)
                        logger.info(f"  Renamed: {audio_path.name} -> {new_name}")
                        sync_results[str(audio_path)] = str(new_path)
                    except OSError as e:
                        logger.error(f"  Failed to rename {audio_path.name}: {e}")
                        unmatched_count += 1
                else:
                    sync_results[str(audio_path)] = str(new_path)

                matched_count += 1
            else:
                logger.info(f"  No matching photo found for {audio_path.name}")
                unmatched_count += 1

        logger.info(
            f"Sync complete: {matched_count} files matched, {unmatched_count} files unmatched, {skipped_count} files skipped"
        )

        if dry_run:
            print("\nDRY RUN - Would rename {} files:".format(len(sync_results)))
            for old_path, new_path in sync_results.items():
                print(f"  {Path(old_path).name} -> {Path(new_path).name}")

        # Write CSV mapping if requested and there are results
        if write_csv and sync_results:
            csv_file = self.write_mapping_csv(sync_results, self.audio_dir)
            if dry_run:
                print(f"\nCSV mapping would be written to: {csv_file}")

        return sync_results
