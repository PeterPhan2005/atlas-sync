import unittest
from unittest.mock import Mock, patch
from pathlib import Path
from tempfile import TemporaryDirectory

from uploader import split_article, sync, types


class SyncTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "123.md"
        self.path.write_text("original")
        self.client = Mock()
        self.docs = self.client.file_search_stores.documents
        self.docs.list.return_value = []
        self.send = self.client.file_search_stores.upload_to_file_search_store
        self.send.return_value = Mock(done=True, error=None)

    def run_sync(self, dry=False):
        return sync(self.client, "fileSearchStores/test", [self.path], dry)

    def test_chunk_boundaries_and_citation(self):
        header = "# Guide\n\nArticle URL: https://support.optisigns.com/hc/en-us/articles/123\n\n"
        words = [str(i) for i in range(401 - len(header.split()))]
        text = header + " ".join(words[:-1])
        self.assertEqual(list(split_article(text)), [text + "\n"])
        first, second = split_article(header + " ".join(words))
        self.assertEqual(len(first.split()), 400)
        self.assertTrue(second.startswith(header))
        self.assertEqual(second.removeprefix(header).split(), words[-41:])

    def test_resume_partial_update(self):
        self.path.write_text("word " * 401)
        old = types.Document(name="old", display_name=self.path.name,
                             state=types.DocumentState.STATE_ACTIVE)
        self.docs.list.return_value = [old]
        self.send.side_effect = [Mock(done=True, error=None), TimeoutError]
        with self.assertRaises(TimeoutError):
            self.run_sync()
        self.docs.delete.assert_not_called()
        first = self.send.call_args_list[0].kwargs["config"]
        self.docs.list.return_value.append(types.Document(
            name="part1", display_name=self.path.name, custom_metadata=first.custom_metadata,
            state=types.DocumentState.STATE_ACTIVE))
        self.send.side_effect = None
        self.send.reset_mock()
        self.assertEqual(self.run_sync()["updated"], 1)
        self.send.assert_called_once()
        fields = self.send.call_args.kwargs["config"].custom_metadata
        self.assertEqual({m.key: m.string_value for m in fields}["part"], "2/2")
        self.docs.delete.assert_called_once_with(name="old", config={"force": True})

    def test_delta(self):
        self.assertEqual(self.run_sync(), dict(added=1, updated=0, skipped=0))
        config = self.send.call_args.kwargs["config"]
        self.docs.list.return_value = [types.Document(
            name="old", display_name=self.path.name, custom_metadata=config.custom_metadata,
            state=types.DocumentState.STATE_ACTIVE)]
        self.assertEqual(self.run_sync()["skipped"], 1)
        self.path.write_text("changed")
        self.assertEqual(self.run_sync(True)["updated"], 1)
        self.send.assert_called_once()
        self.docs.delete.assert_not_called()
        self.assertEqual(self.run_sync()["updated"], 1)
        self.docs.delete.assert_called_once_with(name="old", config={"force": True})

    def test_failed_upload_preserves_original(self):
        self.docs.list.return_value = [types.Document(
            name="old", display_name=self.path.name, state=types.DocumentState.STATE_ACTIVE)]
        self.send.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.run_sync()
        self.docs.delete.assert_not_called()

    @patch("uploader.BASELINE", {"123.md": "outdated"})
    def test_retry_cleanup(self):
        self.run_sync()
        current = self.send.call_args.kwargs["config"].custom_metadata
        self.docs.list.return_value = [types.Document(
            name=name, display_name=self.path.name, custom_metadata=metadata,
            state=types.DocumentState.STATE_ACTIVE)
            for name, metadata in [("old", None), ("new", current)]]
        self.run_sync()
        self.send.assert_called_once()
        self.docs.delete.assert_called_once_with(name="old", config={"force": True})
