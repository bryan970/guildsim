from pathlib import Path
import tempfile
import unittest

from validate_protocol import prepare


class ProtocolUpgradeTests(unittest.TestCase):
    def test_release_archive_uses_the_actual_previous_deployment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, version in [('prior', 4), ('candidate', 5)]:
                source = root / name
                (source / 'proto').mkdir(parents=True)
                (source / 'proto/common.proto').write_text(
                    f'option (current_version_number) = {version};')
                (source / '.deployedprotoversion').write_text(f'saved_version_number: {version}\n')
            original = (root / 'candidate/.deployedprotoversion').read_bytes()
            report = prepare(root / 'prior', root / 'candidate', 'a' * 40, root / 'proof')
            replacement = Path(report['isolatedRoot']) / '.deployedprotoversion'
            self.assertEqual(replacement.read_text(), 'saved_version_number: 4\n')
            self.assertEqual((root / 'candidate/.deployedprotoversion').read_bytes(), original)
            self.assertEqual((report['priorVersion'], report['candidateVersion']), (4, 5))
            with self.assertRaisesRegex(ValueError, 'different source'):
                prepare(root / 'candidate', root / 'candidate', 'b' * 40, root / 'rejected')
            with self.assertRaisesRegex(ValueError, 'outside both'):
                prepare(root / 'prior', root / 'candidate', 'a' * 40, root / 'candidate/proof')
            (root / 'prior/.deployedprotoversion').write_text('saved_version_number: 5\n')
            with self.assertRaisesRegex(ValueError, 'does not match'):
                prepare(root / 'prior', root / 'candidate', 'a' * 40, root / 'rejected')


if __name__ == '__main__':
    unittest.main()
