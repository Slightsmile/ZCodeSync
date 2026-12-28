import contextlib
import io
import json
import os
import pathlib
import stat
import subprocess
import tempfile
import unittest
import urllib.request
import urllib.response
from email.message import Message
from unittest.mock import patch

import zcode_model_refresh as sync


class PrivacyTests(unittest.TestCase):
    def test_redirects_never_trigger_a_second_request(self):
        for kind in ('openai-chat-completions', 'openai-responses', 'anthropic-messages'):
            provider = {'config': {
                'access': {'type': 'api-key', 'apiKey': 'dummy-key'},
                'api': {'type': kind, 'baseUrl': 'https://provider.invalid/v1'},
            }}
            for status in (301, 302, 303, 307, 308):
                with self.subTest(kind=kind, status=status):
                    headers = Message()
                    headers['Location'] = 'https://other.invalid/models'
                    reply = urllib.response.addinfourl(io.BytesIO(), headers,
                                                       'https://provider.invalid/v1/models', status)
                    reply.msg = 'Redirect'
                    with patch.object(urllib.request.HTTPSHandler, 'https_open',
                                      side_effect=[reply]) as send:
                        ids, error = sync.catalog(provider)
                    send.assert_called_once()
                    self.assertIsNone(ids)
                    self.assertIn('redirect blocked', error)
                    self.assertNotIn('dummy-key', error)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = pathlib.Path(folder.name) / 'provider_config.json'
        self.original = json.dumps({'config': {
            'providerConfigRules': {'providerRules': [{'providerId': 'example', 'config': {
                'personalModelIds': [], 'access': {'apiKey': 'dummy-key'},
            }}]},
            'modelConfigRules': {'providerModelRules': []},
        }}).encode()
        self.path.write_bytes(self.original)

    def refresh(self):
        output = io.StringIO()
        with patch.object(sync, 'find_config', return_value=self.path), \
                patch.object(sync, 'catalog', return_value=(['new-model'], None)), \
                patch('builtins.input', return_value='yes'), contextlib.redirect_stdout(output):
            result = sync.main()
        self.assertNotIn('dummy-key', output.getvalue())
        self.assertFalse(list(self.path.parent.glob('*.tmp')))
        return result

    def test_private_backup_and_replacement(self):
        self.assertEqual(self.refresh(), 0)
        backup, = self.path.parent.glob('*.bak')
        self.assertEqual(backup.read_bytes(), self.original)
        self.assertIn(b'new-model', self.path.read_bytes())
        for path in (backup, self.path):
            if os.name == 'nt':
                # Inspect the actual ACL independently of the code that created it.
                shell = pathlib.Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
                subprocess.run([str(shell), '-NoProfile', '-NonInteractive', '-Command', '''
                    $ErrorActionPreference = 'Stop'
                    $acl = [System.IO.File]::GetAccessControl($env:TEST_SETTINGS_PATH)
                    $sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
                    $rules = $acl.GetAccessRules($true, $true, $sid.GetType())
                    if (!$acl.AreAccessRulesProtected -or $rules.Count -ne 1 -or
                        $rules[0].IdentityReference -ne $sid -or $rules[0].AccessControlType -ne 'Allow') { exit 1 }
                '''], env=dict(os.environ, TEST_SETTINGS_PATH=str(path)), check=True)
            else:
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_backup_creation_failure_aborts_save(self):
        create = sync.create_private_file

        def deny_backup(path):
            if path.suffix == '.bak':
                raise PermissionError()
            return create(path)

        with patch.object(sync, 'create_private_file', side_effect=deny_backup):
            self.assertEqual(self.refresh(), 1)
        self.assertEqual(self.path.read_bytes(), self.original)

    def test_existing_file_is_not_overwritten(self):
        with self.assertRaises(FileExistsError):
            with sync.create_private_file(self.path):
                self.fail('Existing settings were opened for writing')
        self.assertEqual(self.path.read_bytes(), self.original)
