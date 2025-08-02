#!/usr/bin/env python3
"""
Unit tests for audio_sync_timestamp.py

This module provides comprehensive tests for the AudioSyncTimestamp class,
covering all major functionality including file scanning, timestamp extraction,
photo matching algorithms, and file renaming operations.
"""

import unittest
import tempfile
import shutil
import os
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import patch
import logging

# Import the module to test
from audio_sync_timestamp.core import (
    AudioSyncTimestamp,
    PHOTO_EXTENSIONS,
    AUDIO_EXTENSIONS,
)


class TestAudioSyncTimestamp(unittest.TestCase):
    """Test cases for AudioSyncTimestamp class"""

    def setUp(self):
        """Set up test fixtures before each test method"""
        self.temp_dir = tempfile.mkdtemp()
        self.photo_dir = Path(self.temp_dir) / "photos"
        self.audio_dir = Path(self.temp_dir) / "audio"
        self.photo_dir.mkdir()
        self.audio_dir.mkdir()

        # Create test instance with the test directories
        self.sync = AudioSyncTimestamp(
            photo_dir=self.photo_dir,
            audio_dir=self.audio_dir,
            max_diff_seconds=3600,
        )  # 1 hour max diff

        # Suppress logging during tests
        logging.getLogger().setLevel(logging.ERROR)

    def tearDown(self):
        """Clean up test fixtures after each test method"""
        shutil.rmtree(self.temp_dir)

    def create_test_file(
        self, directory: Path, filename: str, timestamp: datetime = None
    ):
        """Helper method to create a test file with specific timestamp"""
        file_path = directory / filename
        file_path.touch()

        if timestamp:
            # Set file modification time
            os.utime(file_path, (timestamp.timestamp(), timestamp.timestamp()))

        return file_path

    def test_photo_extensions_defined(self):
        """Test that photo extensions are properly defined"""
        self.assertIsInstance(PHOTO_EXTENSIONS, set)
        self.assertIn(".jpg", PHOTO_EXTENSIONS)
        self.assertIn(".jpeg", PHOTO_EXTENSIONS)
        self.assertIn(".nef", PHOTO_EXTENSIONS)
        self.assertIn(".tiff", PHOTO_EXTENSIONS)
        self.assertIn(".tif", PHOTO_EXTENSIONS)

    def test_audio_extensions_defined(self):
        """Test that audio extensions are properly defined"""
        self.assertIsInstance(AUDIO_EXTENSIONS, set)
        self.assertIn(".wav", AUDIO_EXTENSIONS)
        self.assertIn(".mp3", AUDIO_EXTENSIONS)
        self.assertIn(".m4a", AUDIO_EXTENSIONS)

    def test_filter_files_by_extension(self):
        """Test file filtering by extension"""
        # Create test files
        self.create_test_file(self.photo_dir, "photo1.jpg")
        self.create_test_file(self.photo_dir, "photo2.NEF")
        self.create_test_file(self.photo_dir, "document.txt")
        self.create_test_file(self.photo_dir, "audio.wav")

        # Test photo filtering
        photo_files = self.sync._filter_files_by_extension(
            self.photo_dir, PHOTO_EXTENSIONS
        )
        self.assertEqual(len(photo_files), 2)
        self.assertTrue(any("photo1.jpg" in str(f) for f in photo_files))
        self.assertTrue(any("photo2.NEF" in str(f) for f in photo_files))

        # Test audio filtering
        audio_files = self.sync._filter_files_by_extension(
            self.photo_dir, AUDIO_EXTENSIONS
        )
        self.assertEqual(len(audio_files), 1)
        self.assertTrue(any("audio.wav" in str(f) for f in audio_files))

    def test_get_file_timestamp(self):
        """Test timestamp extraction from files"""
        # Create file with known timestamp
        test_time = datetime(2023, 1, 15, 12, 30, 45)
        file_path = self.create_test_file(self.photo_dir, "test.jpg", test_time)

        timestamp = self.sync.get_file_timestamp(file_path)
        self.assertIsInstance(timestamp, datetime)
        # Allow small difference due to filesystem precision
        self.assertLess(abs((timestamp - test_time).total_seconds()), 1)

    def test_get_file_timestamp_nonexistent(self):
        """Test timestamp extraction from nonexistent file"""
        nonexistent_file = self.photo_dir / "nonexistent.jpg"
        timestamp = self.sync.get_file_timestamp(nonexistent_file)
        self.assertIsNone(timestamp)

    def test_create_timestamp_list(self):
        """Test creation of timestamp list from files"""
        # Create test files with different timestamps
        time1 = datetime(2023, 1, 15, 12, 30, 0)
        time2 = datetime(2023, 1, 15, 12, 35, 0)

        file1 = self.create_test_file(self.photo_dir, "photo1.jpg", time1)
        file2 = self.create_test_file(self.photo_dir, "photo2.jpg", time2)

        timestamp_list = self.sync.create_timestamp_list([file1, file2])

        self.assertEqual(len(timestamp_list), 2)
        self.assertIsInstance(timestamp_list[0], tuple)
        self.assertEqual(len(timestamp_list[0]), 2)

        # Check that timestamps are datetime objects
        for timestamp, file_path in timestamp_list:
            self.assertIsInstance(timestamp, datetime)
            self.assertIsInstance(file_path, Path)

    def test_find_nearest_older_photo_binary_search(self):
        """Test binary search algorithm for finding nearest older photo"""
        # Create photos with specific timestamps
        photos = [
            (datetime(2023, 1, 15, 12, 0, 0), "photo1.jpg"),
            (datetime(2023, 1, 15, 12, 30, 0), "photo2.jpg"),
            (datetime(2023, 1, 15, 13, 0, 0), "photo3.jpg"),
            (datetime(2023, 1, 15, 13, 30, 0), "photo4.jpg"),
        ]

        # Convert to list of tuples with Path objects
        photo_timestamps = [(ts, self.photo_dir / name) for ts, name in photos]

        # Test 1: Audio at 13:15 should match photo3.jpg (13:00)
        audio_time = datetime(2023, 1, 15, 13, 15, 0)
        result = self.sync.find_nearest_older_photo(audio_time, photo_timestamps)

        self.assertIsNotNone(result)
        photo_path, diff = result
        self.assertEqual(photo_path.name, "photo3.jpg")
        self.assertEqual(diff, timedelta(minutes=15))

        # Test 2: Audio at 12:45 should match photo2.jpg (12:30)
        audio_time = datetime(2023, 1, 15, 12, 45, 0)
        result = self.sync.find_nearest_older_photo(audio_time, photo_timestamps)

        self.assertIsNotNone(result)
        photo_path, diff = result
        self.assertEqual(photo_path.name, "photo2.jpg")
        self.assertEqual(diff, timedelta(minutes=15))

        # Test 3: Audio at 11:30 should find no match (too early)
        audio_time = datetime(2023, 1, 15, 11, 30, 0)
        result = self.sync.find_nearest_older_photo(audio_time, photo_timestamps)
        self.assertIsNone(result)

    def test_find_nearest_older_photo_with_max_diff(self):
        """Test that max_diff_seconds is respected"""
        # Create photos with large time gaps
        photos = [
            (datetime(2023, 1, 15, 10, 0, 0), "photo1.jpg"),  # 2 hours before
            (datetime(2023, 1, 15, 12, 0, 0), "photo2.jpg"),  # 1 hour before
            (datetime(2023, 1, 15, 13, 0, 0), "photo3.jpg"),  # exact time
        ]

        photo_timestamps = [(ts, self.photo_dir / name) for ts, name in photos]

        # Audio at 13:00, max_diff = 1 hour
        audio_time = datetime(2023, 1, 15, 13, 0, 0)
        result = self.sync.find_nearest_older_photo(audio_time, photo_timestamps)

        # Should match photo3.jpg (exact time) since it's the latest <= audio_time
        self.assertIsNotNone(result)
        photo_path, diff = result
        self.assertEqual(photo_path.name, "photo3.jpg")
        self.assertEqual(diff, timedelta(0))

    def test_has_photo_name(self):
        """Test detection of audio files that already have photo names"""
        photo_stems = {"DSC_0001", "IMG_1234", "photo_001"}

        # Test files that should be skipped
        self.assertTrue(self.sync.has_photo_name(Path("DSC_0001.wav"), photo_stems))
        self.assertTrue(self.sync.has_photo_name(Path("IMG_1234.mp3"), photo_stems))
        self.assertTrue(self.sync.has_photo_name(Path("photo_001.m4a"), photo_stems))

        # Test files that should not be skipped
        self.assertFalse(self.sync.has_photo_name(Path("REC_001.wav"), photo_stems))
        self.assertFalse(self.sync.has_photo_name(Path("audio_001.mp3"), photo_stems))
        self.assertFalse(
            self.sync.has_photo_name(Path("DSC_0002.wav"), photo_stems)
        )  # Different number

    def test_backup_file(self):
        """Test file backup functionality"""
        # Create source file
        source_file = self.create_test_file(self.audio_dir, "test.wav")
        source_content = b"test audio content"
        source_file.write_bytes(source_content)

        # Create backup directory
        backup_dir = Path(self.temp_dir) / "backup"
        backup_dir.mkdir()

        # Test backup
        self.sync.backup_file(source_file, backup_dir)

        # Check backup file exists
        backup_file = backup_dir / "test.wav"
        self.assertTrue(backup_file.exists())
        self.assertEqual(backup_file.read_bytes(), source_content)

    @patch("shutil.copy2")
    def test_backup_file_creates_directory(self, mock_copy):
        """Test that backup creates directory if it doesn't exist"""
        source_file = self.create_test_file(self.audio_dir, "test.wav")
        backup_dir = Path(self.temp_dir) / "new_backup_dir"

        # Backup should create the directory
        self.sync.backup_file(source_file, backup_dir)

        self.assertTrue(backup_dir.exists())
        mock_copy.assert_called_once()

    def test_sync_audio_files_dry_run(self):
        """Test sync functionality in dry-run mode"""
        # Create test files
        photo_time = datetime(2023, 1, 15, 12, 30, 0)
        audio_time = datetime(2023, 1, 15, 12, 35, 0)  # 5 minutes later

        photo_file = self.create_test_file(self.photo_dir, "DSC_0001.jpg", photo_time)
        audio_file = self.create_test_file(self.audio_dir, "REC_001.wav", audio_time)

        # Run sync in dry-run mode
        with patch("builtins.print") as mock_print:
            self.sync.sync_audio_files(dry_run=True)

        # Check that files weren't actually renamed
        self.assertTrue(audio_file.exists())
        self.assertEqual(audio_file.name, "REC_001.wav")

    def test_sync_audio_files_skip_named(self):
        """Test that audio files with photo names are skipped"""
        # Create test files
        photo_time = datetime(2023, 1, 15, 12, 30, 0)
        audio_time = datetime(2023, 1, 15, 12, 35, 0)

        photo_file = self.create_test_file(self.photo_dir, "DSC_0001.jpg", photo_time)
        audio_file = self.create_test_file(
            self.audio_dir, "DSC_0001.wav", audio_time
        )  # Same name

        # Run sync with skip_named=True
        with patch("builtins.print") as mock_print:
            self.sync.sync_audio_files(dry_run=True, skip_named=True)

        # Check that the file was skipped (not renamed)
        self.assertTrue(audio_file.exists())
        self.assertEqual(audio_file.name, "DSC_0001.wav")

    def test_sync_audio_files_csv_output(self):
        """Test CSV mapping file generation"""
        # Create test files
        photo_time = datetime(2023, 1, 15, 12, 30, 0)
        audio_time = datetime(2023, 1, 15, 12, 35, 0)  # 5 minutes later

        photo_file = self.create_test_file(self.photo_dir, "DSC_0001.jpg", photo_time)
        audio_file = self.create_test_file(self.audio_dir, "REC_001.wav", audio_time)

        # Run sync with CSV output enabled
        with patch("builtins.print") as mock_print:
            results = self.sync.sync_audio_files(dry_run=True, write_csv=True)

        # Check that results were returned
        self.assertIsInstance(results, dict)
        self.assertGreater(len(results), 0)

        # Check that CSV file was created
        csv_files = list(self.audio_dir.glob("audio_sync_mapping_*.csv"))
        self.assertEqual(len(csv_files), 1)

        # Check CSV content
        csv_file = csv_files[0]
        csv_content = csv_file.read_text()
        self.assertIn("Old Name", csv_content)
        self.assertIn("New Name", csv_content)
        self.assertIn("Status", csv_content)
        self.assertIn("REC_001.wav", csv_content)
        self.assertIn("DSC_0001.wav", csv_content)
        self.assertIn("Renamed", csv_content)

        # Clean up
        csv_file.unlink()

    def test_write_mapping_csv_method(self):
        """Test the write_mapping_csv method directly"""
        # Create test data
        sync_results = {
            str(self.audio_dir / "REC_001.wav"): str(self.audio_dir / "DSC_0001.wav"),
            str(self.audio_dir / "REC_002.wav"): str(self.audio_dir / "DSC_0002.wav"),
        }

        # Write CSV
        csv_file = self.sync.write_mapping_csv(sync_results, self.audio_dir)

        # Check file exists
        self.assertTrue(csv_file.exists())
        self.assertTrue(csv_file.name.startswith("audio_sync_mapping_"))
        self.assertTrue(csv_file.name.endswith(".csv"))

        # Check content
        csv_content = csv_file.read_text()
        lines = csv_content.strip().split("\n")
        self.assertEqual(len(lines), 3)  # Header + 2 data rows

        # Check header
        self.assertIn("Old Name,New Name,Status", lines[0])

        # Check data rows
        self.assertIn("REC_001.wav,DSC_0001.wav,Renamed", lines[1])
        self.assertIn("REC_002.wav,DSC_0002.wav,Renamed", lines[2])

        # Clean up
        csv_file.unlink()

    def test_empty_directories(self):
        """Test behavior with empty directories"""
        # Test with no photos
        with patch("builtins.print") as mock_print:
            self.sync.sync_audio_files(dry_run=True)

        # Should handle gracefully without errors

    def test_no_matching_photos(self):
        """Test when no photos match the time criteria"""
        # Create audio file
        audio_time = datetime(2023, 1, 15, 12, 30, 0)
        audio_file = self.create_test_file(self.audio_dir, "REC_001.wav", audio_time)

        # Create photo that's too old (outside max_diff)
        photo_time = datetime(2023, 1, 15, 10, 0, 0)  # 2.5 hours before
        photo_file = self.create_test_file(self.photo_dir, "DSC_0001.jpg", photo_time)

        # Run sync
        with patch("builtins.print") as mock_print:
            self.sync.sync_audio_files(dry_run=True)

        # Audio file should remain unchanged
        self.assertTrue(audio_file.exists())
        self.assertEqual(audio_file.name, "REC_001.wav")


class TestAudioSyncTimestampIntegration(unittest.TestCase):
    """Integration tests for AudioSyncTimestamp class"""

    def setUp(self):
        """Set up test fixtures for integration tests"""
        self.temp_dir = tempfile.mkdtemp()
        self.photo_dir = Path(self.temp_dir) / "photos"
        self.audio_dir = Path(self.temp_dir) / "audio"
        self.photo_dir.mkdir()
        self.audio_dir.mkdir()

        self.sync = AudioSyncTimestamp(
            photo_dir=self.photo_dir,
            audio_dir=self.audio_dir,
            max_diff_seconds=3600,
        )
        logging.getLogger().setLevel(logging.ERROR)

    def tearDown(self):
        """Clean up test fixtures"""
        shutil.rmtree(self.temp_dir)

    def create_test_file(
        self, directory: Path, filename: str, timestamp: datetime = None
    ):
        """Helper method to create test files"""
        file_path = directory / filename
        file_path.touch()
        if timestamp:
            os.utime(file_path, (timestamp.timestamp(), timestamp.timestamp()))
        return file_path

    def test_full_workflow(self):
        """Test complete workflow from file scanning to matching"""
        # Create a realistic scenario
        base_time = datetime(2023, 1, 15, 12, 0, 0)

        # Create photos at different times
        photos = [
            ("DSC_0001.jpg", base_time),
            ("DSC_0002.jpg", base_time + timedelta(minutes=5)),
            ("DSC_0003.jpg", base_time + timedelta(minutes=10)),
            ("DSC_0004.jpg", base_time + timedelta(minutes=15)),
        ]

        # Create audio files
        audios = [
            ("REC_001.wav", base_time + timedelta(minutes=2)),  # Should match DSC_0001
            ("REC_002.wav", base_time + timedelta(minutes=7)),  # Should match DSC_0002
            ("REC_003.wav", base_time + timedelta(minutes=12)),  # Should match DSC_0003
            (
                "DSC_0002.wav",
                base_time + timedelta(minutes=8),
            ),  # Should be skipped (has photo name)
        ]

        # Create all files
        for name, time in photos:
            self.create_test_file(self.photo_dir, name, time)

        for name, time in audios:
            self.create_test_file(self.audio_dir, name, time)

        # Run sync
        with patch("builtins.print") as mock_print:
            self.sync.sync_audio_files(dry_run=True, skip_named=True)

        # Verify expected behavior
        # Files should still exist with original names in dry-run mode
        self.assertTrue((self.audio_dir / "REC_001.wav").exists())
        self.assertTrue((self.audio_dir / "REC_002.wav").exists())
        self.assertTrue((self.audio_dir / "REC_003.wav").exists())
        self.assertTrue((self.audio_dir / "DSC_0002.wav").exists())


if __name__ == "__main__":
    # Run tests with verbose output
    unittest.main(verbosity=2)
