import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import wiki_chat as app


class SearchTests(unittest.TestCase):
    def test_korean_phrase_resolves_index_link_and_reads_full_document(self):
        found = app.search_wiki("위키에서 G마켓 자격요건 알려줘")
        self.assertEqual(found[0]["filename"], "G마켓.md")
        self.assertIn("## 필수 요건", found[0]["content"])
        self.assertIn("CRM", found[0]["content"])

    def test_no_match(self):
        self.assertEqual(app.search_wiki("태양계의 행성 수는?"), [])

    def test_only_indexed_documents_are_eligible(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.md").write_text("- [SQL](SQL.md): 쿼리\n", encoding="utf-8")
            (root / "SQL.md").write_text("## SQL\n쿼리", encoding="utf-8")
            (root / "파이썬.md").write_text("파이썬", encoding="utf-8")
            self.assertEqual(app.search_wiki("파이썬", root), [])
            self.assertEqual(app.search_wiki("SQL", root)[0]["content"], "## SQL\n쿼리")


class ChatTests(unittest.TestCase):
    def test_greeting_uses_no_tool(self):
        def direct(messages, allow_tools):
            self.assertTrue(allow_tools)
            self.assertEqual(len(messages), 2)
            return {"role": "assistant", "content": "안녕하세요!"}
        def never(_):
            self.fail("no wiki access expected")
        self.assertEqual(app.answer_question("안녕", direct, never),
                         {"answer": "안녕하세요!", "tools": [], "sources": []})

    def test_tool_results_returned_to_model_and_sources_to_client(self):
        doc = {"filename": "SQL.md", "content": "문서 내용", "title": "SQL"}
        def search(query):
            self.assertEqual(query, "SQL")
            return [doc]
        def complete(messages, allow_tools):
            if allow_tools:
                return {"role": "assistant", "content": None, "tool_calls": [{
                    "id":"call_1","type":"function","function":{
                        "name":"search_wiki","arguments":json.dumps({"query":"SQL"})
                    }
                }]}
            result = messages[-1]
            self.assertEqual(result["tool_call_id"], "call_1")
            self.assertEqual(json.loads(result["content"])["documents"], [doc])
            return {"role":"assistant","content":"위키의 SQL 문서를 참고했어요."}
        answer = app.answer_question("위키에서 SQL 찾아줘", complete, search)
        self.assertEqual(answer["tools"], ["search_wiki"])
        self.assertEqual(answer["sources"], ["SQL.md"])

    def test_empty_search_is_not_reported_as_a_source(self):
        def complete(messages, allow_tools):
            if not allow_tools:
                self.fail("An empty result needs no second model call")
            return {"role":"assistant","tool_calls":[{"id":"call_2","type":"function",
                "function":{"name":"search_wiki","arguments":"{\"query\":\"화성\"}"}}]}
        answer = app.answer_question("위키에 화성이 나와?", complete, lambda _: [])
        self.assertIn("위키에서 관련 문서를 찾지 못", answer["answer"])
        self.assertEqual(answer["tools"], ["search_wiki"])
        self.assertEqual(answer["sources"], [])


if __name__ == "__main__":
    unittest.main()
