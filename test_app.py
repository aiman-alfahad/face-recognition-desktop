import tempfile
import unittest
from pathlib import Path

import numpy as np

from app import Gallery, SIZE, SAMPLES, App


class GalleryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'profiles.db'
        self.gallery = Gallery(self.path)
        self.addCleanup(self.gallery.db.close)
        self.grid = np.indices((SIZE, SIZE))[0].astype(np.uint8)

    def test_profiles(self):
        self.assertEqual(self.gallery.match(self.grid), 'Unknown')
        self.gallery.add('First', [self.grid] * SAMPLES)
        self.gallery.add('Second', [self.grid.T.copy()] * SAMPLES)
        reopened = Gallery(self.path)
        self.addCleanup(reopened.db.close)
        self.assertEqual(reopened.match(self.grid), 'First')
        self.assertEqual(reopened.match(self.grid.T.copy()), 'Second')
        reopened.remove('First')
        self.assertEqual(list(reopened.names.values()), ['Second'])
        reopened.remove('Second')
        self.assertEqual(reopened.match(self.grid), 'Unknown')

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            self.gallery.add('Partial', [self.grid])
        self.assertFalse(self.gallery.names)
