import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import languages


class RenameTest(unittest.TestCase):
    def test_only_edits_to_renamed_files_count(self):
        files = [
            dict(filename='src/new.kt', status='renamed', changes=6, additions=2, deletions=4),
            dict(filename='src/moved.js', status='renamed', changes=0, additions=0, deletions=0),
            dict(filename='vendor/lib.py', status='renamed', changes=4, additions=4, deletions=0),
        ]
        with tempfile.TemporaryDirectory() as tmp, patch.object(languages, 'CACHE', Path(tmp)), \
                patch.object(languages, 'api', return_value={'files': files}) as api:
            key = ('example/project', 'abc')
            (Path(tmp) / 'v2-abc').write_text('{}')
            expected = {'Kotlin': 11.0}  # 5 + 3 * sqrt(2 + 4 / 2)
            self.assertEqual(languages.work_for_commit(key), expected)
            self.assertEqual(languages.work_for_commit(key), expected)
            api.assert_called_once()


if __name__ == '__main__':
    unittest.main()
