import sqlite3
import unittest
from comment_lab.demo import MockLLM
from comment_lab.pipeline import Comment, analyze, analyze_and_store


class PipelineTests(unittest.TestCase):
    def test_maps_reordered_responses_to_original_ids(self):
        result = analyze(["합성 의견 첫번째", "짧음", "제외표식 문장입니다", "합성 의견 네번째"], MockLLM())
        self.assertEqual([row["id"] for row in result.records], [0, 3])
        self.assertIn("네번째", result.records[1]["augmented"])
        self.assertEqual({row["reason"] for row in result.excluded}, {"length", "moderation"})

    def test_limits_unique_input_and_keeps_iqr_as_reference(self):
        rows = ["합성 테스트 문장 번호 " + str(number) for number in range(24)]
        result = analyze([rows[0], *rows], MockLLM())
        self.assertEqual((result.input_count, len(result.records)), (20, 20))
        self.assertEqual(result.excluded[0]["reason"], "duplicate")
        self.assertIsNotNone(result.iqr)

    def test_handles_empty_input_without_model_calls(self):
        result = analyze(["a"], object(), with_summary=True)
        self.assertEqual(result.records, ())
        self.assertIsNone(result.iqr)

    def test_required_stage_failure_leaves_no_record(self):
        class Broken(MockLLM):
            def augment(self, comments):
                return [Comment(999, "unrelated")]
        with sqlite3.connect(":memory:") as db:
            with self.assertRaises(ValueError):
                analyze_and_store(db, ["합성 테스트 댓글입니다"], Broken())
            self.assertEqual(db.execute("SELECT name FROM sqlite_master").fetchall(), [])

    def test_optional_summary_failure_preserves_result(self):
        class Broken(MockLLM):
            def summarize(self, comments):
                raise TimeoutError
        with sqlite3.connect(":memory:") as db:
            result = analyze_and_store(db, ["합성 테스트 댓글입니다"], Broken(), with_summary=True)
            self.assertIsNotNone(result.warning)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM analyses").fetchone()[0], 1)
