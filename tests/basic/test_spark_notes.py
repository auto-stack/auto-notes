"""Fast negative controls for the service observations. No native launch here."""
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_spark_notes as spark
import verify_spark_stale as stale
from verify_spark_editor import check_draft


class EvidenceTests(unittest.TestCase):
    def test_contending_writer_must_not_commit(self):
        reply = dict(ok=False, err_code="second_writer", replayed=False, receipt={"request_id": ""})
        stale.verify_refused(reply, "second_writer")
        for change in (dict(ok=True), dict(err_code="revision_conflict"), dict(replayed=True),
                       dict(receipt={"request_id": "kept"})):
            with self.subTest(change=change), self.assertRaisesRegex(AssertionError, "without receipt"):
                stale.verify_refused(dict(reply, **change), "second_writer")
    def test_refusal_must_preserve_draft(self):
        state = dict(id=1, title=spark.TITLE, body=spark.B, revision=2, count=1,
                     dirty=True, conflict=True)
        check_draft(state, spark.B, 2, dirty=True, failed=True)
        for change in (dict(body=spark.A), dict(revision=3), dict(dirty=False),
                       dict(conflict=False), dict(id=2)):
            with self.subTest(change=change), self.assertRaisesRegex(AssertionError, "editor state"):
                check_draft(dict(state, **change), spark.B, 2, dirty=True, failed=True)

    def test_wrong_directory(self):
        status = dict(loaded=True, data_dir="/isolated/auto-notes/data")
        spark.verify_directory(status, Path(status["data_dir"]))
        with self.assertRaisesRegex(AssertionError, "directory"):
            spark.verify_directory(status, Path("/isolated/autoos/notes"))

    def test_failed_write_must_be_terminal(self):
        reply = dict(ok=False, err_code="second_writer", replayed=False, receipt={"request_id": ""})
        spark.verify_rejection(reply, {"second_writer"})
        for change in (dict(ok=True), dict(err_code=""), dict(replayed=True),
                       dict(receipt={"request_id": "stale"})):
            with self.subTest(change=change), self.assertRaisesRegex(AssertionError, "refusal"):
                spark.verify_rejection(dict(reply, **change), {"second_writer"})

    def test_stale_or_duplicate_success(self):
        receipt = dict(note_id="n-1", revision=2, request_id="r2", status="committed")
        doc = dict(note_id="n-1", legacy_id=1, revision=2, body=spark.B)
        reply = dict(ok=True, replayed=False, receipt=receipt, doc=doc)
        spark.verify_save(reply, "r2", 2, spark.B)
        for change in (dict(replayed=True), dict(doc=dict(doc, body=spark.A)),
                       dict(receipt=dict(receipt, revision=1)), dict(receipt=dict(receipt, request_id="r1"))):
            with self.subTest(change=change), self.assertRaisesRegex(AssertionError, "receipt"):
                spark.verify_save(dict(reply, **change), "r2", 2, spark.B)

    @patch.object(spark, "snapshot")
    def test_wrong_durable_state(self, snapshot):
        history = [("r1", spark.A)]
        note = ("n-1", 1, 1, spark.TITLE, spark.A)
        row = ("r1", "n-1", "create", 1, '{"body":"初稿：青山。"}')
        snapshot.return_value = [note], [row]
        spark.verify_disk(None, history)
        for state in (([note, note], [row]), ([note], [row, row]),
                      ([note[:-1] + (spark.B,)], [row]), ([note], [row[:-1] + ('{"body":"旧"}',)])):
            snapshot.return_value = state
            with self.subTest(state=state), self.assertRaises(AssertionError):
                spark.verify_disk(None, history)
