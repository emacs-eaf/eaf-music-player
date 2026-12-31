"""Offline regressions for issue #119. No EAF, Qt or account required."""
import importlib.util
import io
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import MagicMock, patch

import requests


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parents[1] / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Loading the full app would instantiate providers and read the user's settings.
utils = load_module("utils", "music_service/utils.py")
modules = {name: MagicMock() for name in (
    'core.utils', 'core.webengine', 'PyQt6.QtCore', 'music_service',
    'music_service.netease')}
modules['music_service.utils'] = utils
modules['music_service'].utils = utils
modules['core.utils'].PostGui.return_value = lambda f: f
modules['PyQt6.QtCore'].QThread = object
with patch.dict(sys.modules, modules):
    backend = load_module("netease_backend", "netease_backend.py")


def response(status, content):
    reply = MagicMock(status_code=status)
    reply.__enter__.return_value = reply
    reply.iter_content.return_value = [content]
    return reply


def silence():
    data = io.BytesIO()
    with wave.open(data, 'wb') as audio:
        audio.setparams((1, 1, 8000, 0, 'NONE', 'NONE'))
        audio.writeframes(bytes([128]) * 800)
    return data.getvalue()


class CloudTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'track.mp3'
        self.player = object.__new__(backend.NeteaseBackend)
        self.player._api = MagicMock()
        self.player._exec_js = MagicMock()
        self.player._thread_post = MagicMock()
        self.player._buffer = MagicMock()
        self.player.music_cache_dir = tmp.name

    @patch.object(utils.requests, 'get')
    def test_invalid_responses_do_not_replace_cache(self, get):
        self.path.write_bytes(silence())
        for status, body in [(403, b'forbidden'), (200, b'<html>error'), (200, b'')]:
            get.return_value = response(status, body)
            self.assertFalse(utils.cache_audio(lambda: 'fixture', self.path))
            self.assertEqual(self.path.read_bytes(), silence())
            self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    @patch.object(utils.requests, 'get')
    def test_retry_renews_url_and_repairs_an_invalid_cache(self, get):
        self.path.write_bytes(b'<html>error')
        get.side_effect = [requests.Timeout(), response(200, silence())]
        resolve = self.player._api.get_exhigh_song_url
        resolve.side_effect = ['one', 'two']
        self.assertEqual(self.player._prepare_audio(7, self.path, True), self.path)
        self.assertEqual([c.args[0] for c in get.call_args_list], ['one', 'two'])
        self.assertEqual(self.player._prepare_audio(7, self.path, True), self.path)
        self.assertEqual(resolve.call_count, 2)

    def test_playlist_selection_uses_worker_and_ignores_stale_results(self):
        self.player._track_infos = {7: dict(name='title', artist='artist')}
        self.player.fetch_track_audio_source(7, 'cloud_7')
        self.player._thread_post.assert_called_once()
        self.player._buffer.is_current_play_track.return_value = False
        self.player._handle_fetch_audio_source('old.mp3', 'cloud_7')
        self.player._exec_js.assert_not_called()
        self.player._buffer.is_current_play_track.return_value = True
        self.player._handle_fetch_audio_source('new.mp3', 'cloud_9')
        self.player._exec_js.assert_called_once_with(
            'cloudUpdateTrackAudioSource', Path('new.mp3').resolve().as_uri())

    def test_unavailable_source_does_not_start_a_transfer(self):
        self.assertIsNone(self.player._prepare_audio(7, self.path, False))
        self.player._api.get_exhigh_song_url.assert_not_called()
        self.player._api.get_song_url.assert_not_called()

    def test_qr_waits_for_key_and_stops_when_rejected(self):
        self.player._handle_qr_created(None, None)
        self.player._thread_post.assert_not_called()
        self.player._handle_qr_created({'qrcode': 'fixture'}, None)
        self.player._thread_post.assert_called_once_with(self.player._loop_check_qrcode)
        self.player._api.login_qr_check.return_value = {'code': 8821}
        self.player._loop_check_qrcode()
        self.player._api.login_qr_check.assert_called_once()
        self.assertIn('8821', self.player._exec_js.call_args.args[1]['error'])
