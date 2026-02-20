"""Tests for ASD file loader."""

import pytest
import numpy as np
from pathlib import Path

from app.io import load_asd, load_multiple_asd, ASDLoaderError
from app.model import Spectrum


def test_load_asd_file(tmp_path):
    """Test loading a valid ASD file (requires real ASD files)."""
    # This test would need actual ASD files
    # For now, just test error handling
    fake_file = tmp_path / "fake.asd"
    fake_file.touch()
    
    with pytest.raises(ASDLoaderError):
        load_asd(fake_file)


def test_load_nonexistent_file():
    """Test loading a non-existent file."""
    with pytest.raises(ASDLoaderError, match="File not found"):
        load_asd("nonexistent.asd")


def test_load_non_asd_file(tmp_path):
    """Test loading a non-ASD file."""
    txt_file = tmp_path / "test.txt"
    txt_file.write_text("not an asd file")
    
    with pytest.raises(ASDLoaderError, match="not an ASD file"):
        load_asd(txt_file)


def test_load_multiple_asd():
    """Test loading multiple files with some failures."""
    files = [
        "nonexistent1.asd",
        "nonexistent2.asd",
    ]
    
    # Should return empty list but not crash
    result = load_multiple_asd(files)
    assert isinstance(result, list)
    assert len(result) == 0
