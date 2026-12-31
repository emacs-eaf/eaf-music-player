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
modules['music_service.base'] = load_module('base', 'music_service/base.py')
modules['music_service.utils'] = utils
modules['music_service'].utils = utils
modules['PyQt6.QtCore'].QThread = object
with patch.dict(sys.modules, modules):
    provider = load_module('netease', 'music_service/netease.py')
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
        with patch.object(backend, 'get_emacs_var', return_value=tmp.name), \
                patch.object(backend, 'QTimer'):
            self.player = backend.NeteaseBackend(MagicMock())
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

    def start_qr(self):
        self.player.start_login()
        generation = self.player._login_generation
        self.player._api.api_login_qr_create.return_value = 'fixture'
        self.player._handle_qr_created({'unikey': 'placeholder'}, generation)
        return generation

    def test_rejected_qr_requires_explicit_retry_and_ignores_old_callbacks(self):
        generation = self.start_qr()
        self.player._poll_login()
        self.player._thread_post.assert_called_with(
            self.player._api.api_login_qr_check, self.player._handle_qr_check,
            generation, 'placeholder')
        self.player._handle_qr_check({'code': 8821, 'redirectUrl': 'ignored'}, generation)
        error = self.player._exec_js.call_args.args[1]
        self.assertIn('8821', error['error'])
        self.assertNotIn('ignored', str(error))
        self.player._poll_timer.stop.assert_called_once()
        self.player._thread_post.reset_mock()
        self.player._poll_login()
        self.player._thread_post.assert_not_called()
        self.player.start_login()
        self.player.start_login()
        self.player._handle_qr_check({'code': 803}, generation)
        self.player._handle_qr_created({'unikey': 'stale'}, generation)
        self.player._thread_post.assert_called_once()
        self.assertFalse(self.player._logined)
        self.assertIsNone(self.player._qr_key)

    def test_success_requires_provider_confirmation_before_refresh(self):
        generation = self.start_qr()
        for code, status in [(801, 'waiting'), (802, 'confirm'), (803, 'verifying')]:
            self.player._handle_qr_check({'code': code}, generation)
            self.assertEqual(self.player._exec_js.call_args.args[1]['status'], status)
        self.assertFalse(self.player._logined)
        self.player._thread_post.assert_called_with(
            self.player._api.is_login, self.player._verify_login, generation)
        self.player.refresh_playlists = MagicMock()
        self.player._verify_login(True, generation)
        self.player._verify_login(True, generation)
        self.player._exec_js.assert_called_with('cloudUpdateLoginState', True)
        self.player.refresh_playlists.assert_called_once()
        self.assertTrue(self.player._logined)

    def test_expired_or_failed_login_can_retry(self):
        for result in (None, {'code': 800}, {'code': -1}):
            generation = self.start_qr()
            self.player._handle_qr_check(result, generation)
            self.assertIn('error', self.player._exec_js.call_args.args[1])
            self.assertFalse(self.player._login_active)
        generation = self.start_qr()
        self.player._handle_qr_check({'code': 803}, generation)
        self.player._verify_login(False, generation)
        self.assertFalse(self.player._logined)
        self.assertIn('error', self.player._exec_js.call_args.args[1])

    def test_rejection_at_code_creation_does_not_start_polling(self):
        self.player.start_login()
        self.player._handle_qr_created({'code': 8821}, self.player._login_generation)
        self.player._poll_timer.start.assert_not_called()
        self.assertIn('8821', self.player._exec_js.call_args.args[1]['error'])

    def test_missing_key_and_deadline_stop_polling(self):
        self.player.start_login()
        self.player._handle_qr_created(None, self.player._login_generation)
        self.player._poll_timer.start.assert_not_called()
        self.start_qr()
        self.player._qr_deadline = 0
        self.player._thread_post.reset_mock()
        self.player._poll_login()
        self.player._thread_post.assert_not_called()
        self.assertFalse(self.player._login_active)

    def test_close_invalidates_workers_and_queued_callbacks(self):
        generation = self.start_qr()
        task = MagicMock()
        self.player._thread_caches.append(task)
        self.player.close()
        self.assertIsNone(task._handle_func)
        self.player._exec_js.reset_mock()
        self.player._thread_post.reset_mock()
        self.player._handle_qr_check({'code': 803}, generation)
        self.player._verify_login(True, generation)
        self.player._poll_login()
        self.player.start_login()
        self.player._thread_post.assert_not_called()
        self.player._exec_js.assert_not_called()

    def test_damaged_playlist_cache_does_not_block_sign_in(self):
        with patch.object(utils, 'get_db_cache_file', return_value=self.path):
            for content in ('[]', '{', '[null]', '[{}]', 'null'):
                self.path.write_text(content)
                self.player.init_app(0)
                self.player._thread_post.assert_called_once_with(
                    self.player._api.is_login, self.player._handle_user_login,
                    self.player._login_generation)
                self.player._thread_post.reset_mock()


class ProviderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache = Path(tmp.name) / 'fixture.json'
        files = patch.object(provider, 'get_cookie_cache_file', return_value=str(self.cache))
        files.start()
        self.addCleanup(files.stop)
        network = patch.object(requests.Session, 'request', side_effect=AssertionError)
        self.request = network.start()
        self.addCleanup(network.stop)

    def test_new_or_damaged_login_cache_starts_signed_out(self):
        for content in (None, '{', '[]', '{"invalid": 3}'):
            if content is not None:
                self.cache.write_text(content)
            api = provider.NeteaseMusicApi()
            self.assertFalse(api._session.cookies)
        self.request.assert_not_called()

    def test_login_cache_replacement_is_atomic(self):
        api = provider.NeteaseMusicApi()
        api._session.cookies.set('fixture', 'one')
        api._save_cookies()
        previous = self.cache.read_bytes()
        api._session.cookies.set('fixture', 'two')
        with patch.object(provider.os, 'replace', side_effect=OSError):
            api._save_cookies()
        self.assertEqual(self.cache.read_bytes(), previous)
        self.assertEqual(list(self.cache.parent.iterdir()), [self.cache])
        self.request.assert_not_called()

    def test_no_playlist_request_without_an_account(self):
        api = provider.NeteaseMusicApi()
        api.api_user_account = MagicMock(return_value=None)
        api.api_user_playlist = MagicMock()
        self.assertFalse(api.get_user_playlist())
        api.api_user_playlist.assert_not_called()
        self.request.assert_not_called()
