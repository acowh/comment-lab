"""Use synthetic inputs and a deterministic Mock LLM without network access."""
from dataclasses import asdict
import json
import sqlite3
from .pipeline import Comment, analyze_and_store


class MockLLM:
    def moderate(self, comments):
        return [item.id for item in comments if "제외표식" in item.text]

    def augment(self, comments):
        return [Comment(item.id, "합성 변환: " + item.text) for item in reversed(comments)]

    def summarize(self, comments):
        return "합성 의견 " + str(len(comments)) + "건"


if __name__ == "__main__":
    with sqlite3.connect(":memory:") as db:
        result = analyze_and_store(db, ["합성 의견 1입니다!", "짧음", "제외표식이 있는 합성 문장", "합성 의견 2입니다."],
                                   MockLLM(), with_summary=True)
        print(json.dumps(asdict(result), ensure_ascii=False, indent=2))
