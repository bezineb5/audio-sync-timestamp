"""
Audio Sync Timestamp Package

A Python package that automatically syncs WAV file names with the nearest (older) photo based on timestamps.
Perfect for field work where you need to annotate photos with voice memos that can be easily linked in Lightroom.

This package provides both a command-line interface and a Python API for syncing audio files with photos
based on timestamps, making them easily accessible in Lightroom as sidecar files.
"""

from .core import AudioSyncTimestamp, PHOTO_EXTENSIONS, AUDIO_EXTENSIONS

__version__ = "1.0.0"

__all__ = [
    "AudioSyncTimestamp",
    "PHOTO_EXTENSIONS",
    "AUDIO_EXTENSIONS",
]
