import json
import subprocess
from types import SimpleNamespace

import pytest

from converter.media_processing import (
    MediaInfo,
    MediaValidationError,
    convert_media,
    probe_media,
)


def test_probe_rejects_extension_that_does_not_match_media(monkeypatch, tmp_path):
    probe_output = {
        "format": {"format_name": "mp3", "duration": "3"},
        "streams": [{"codec_type": "audio"}],
    }
    def fake_run(arguments, **options):
        assert arguments[0] == "ffprobe"
        assert options["check"] is True
        return SimpleNamespace(stdout=json.dumps(probe_output))

    monkeypatch.setattr("converter.media_processing.subprocess.run", fake_run)

    with pytest.raises(MediaValidationError, match="extension does not match"):
        probe_media(tmp_path / "not-really-mp4.mp4")


def test_probe_does_not_treat_embedded_cover_art_as_video(monkeypatch, tmp_path):
    probe_output = {
        "format": {"format_name": "mp3", "duration": "3"},
        "streams": [
            {"codec_type": "audio"},
            {"codec_type": "video", "disposition": {"attached_pic": 1}},
        ],
    }

    def fake_run(arguments, **options):
        assert arguments[4].endswith("stream_disposition=attached_pic")
        return SimpleNamespace(stdout=json.dumps(probe_output))

    monkeypatch.setattr("converter.media_processing.subprocess.run", fake_run)

    media_info = probe_media(tmp_path / "with-cover.mp3")

    assert media_info.stream_types == {"audio"}


def test_audio_to_mp4_adds_black_video_background(monkeypatch, tmp_path):
    command = []

    def fake_run(arguments, **options):
        assert arguments[0] == "ffmpeg"
        assert options["check"] is True
        assert options["timeout"] > 0
        command.extend(arguments)
        (tmp_path / "converted.mp4").write_bytes(b"converted")
        return subprocess.CompletedProcess(arguments, 0, stdout="", stderr="")

    monkeypatch.setattr("converter.media_processing.subprocess.run", fake_run)

    convert_media(
        tmp_path / "source.mp3",
        tmp_path / "converted.mp4",
        "mp4",
        MediaInfo(frozenset({"mp3"}), frozenset({"audio"}), 3.0),
    )

    assert "color=c=black:s=1280x720:r=30" in command
    assert command[command.index("-c:v") + 1] == "mpeg4"
    assert command[command.index("-tag:v") + 1] == "mp4v"
