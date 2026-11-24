"""Regressions for source selection, continuation and atomic conversation saves."""
import os
from pathlib import Path
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from unittest.mock import patch
from uuid import uuid4

import app
from llm_service import answer
from rag_pipeline import BANKS, DOCS, named_banks


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(patch.stopall)
        patch.object(app, "DB", Path(tmp.name) / "chats.sqlite3").start()
        patch.dict(os.environ, {"FINPATH_OFFLINE":"1"}).start()
        app.init_db()

    def turn(self, question, chat=None, **overrides):
        return dict({"question":question, "request":str(uuid4()),
                     "id":chat["id"] if chat else str(uuid4()),
                     "revision":chat["revision"] if chat else 0,
                     "bank":chat["bank"] if chat else ""}, **overrides)

    def test_bank_coverage_and_source_integrity(self):
        self.assertEqual(len(BANKS),39)
        self.assertEqual(sum(b["group"]=="Public" for b in BANKS),12)
        self.assertEqual(sum(b["group"]=="Private" for b in BANKS),21)
        self.assertTrue(all(len(b["guides"])>=4 for b in BANKS))
        self.assertEqual(len({d["id"] for d in DOCS}),len(DOCS))
        self.assertTrue(all(d["url"].startswith("https://") and d["body"] for d in DOCS))
        self.assertEqual(named_banks("State Bank of India and Central Bank of India"),
                         ["State Bank of India","Central Bank of India"])

    def test_resume_context_and_switch_banks(self):
        c=app.send_turn("one",self.turn("How do I open a savings account at SBI?"))
        self.assertEqual([s["title"] for s in c["turns"][0]["sources"]],["Opening a savings account"])
        with closing(app.connect()) as conn:
            restored=app.get_chat(conn,c["id"],"one")
            self.assertIsNone(app.get_chat(conn,c["id"],"someone-else"))
        c=app.send_turn("one",self.turn("What documents should I have ready?",restored))
        self.assertIn("PAN",c["turns"][-1]["answer"])
        c=app.send_turn("one",self.turn("And what about HDFC?",c))
        self.assertEqual(c["bank"],"HDFC Bank")
        self.assertEqual(c["turns"][-1]["sources"][0]["publisher"],"HDFC Bank")
        c=app.send_turn("one",self.turn("How do I send an RTGS transfer?",c,bank=""))
        self.assertEqual(c["bank"],"")
        self.assertIn("RTGS",c["turns"][-1]["sources"][0]["title"])
        other=app.send_turn("one",self.turn("What documents should I bring?"))
        self.assertEqual(other["turns"][-1]["sources"],[])
        self.assertNotEqual(c["id"],other["id"])

    def test_retry_and_stale_concurrent_updates(self):
        req=self.turn("Trace an NEFT transfer")
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(lambda _:app.send_turn("one",req),range(2)))
        self.assertEqual(results[0],results[1])
        self.assertEqual(results[0]["revision"],1)
        old=self.turn("Send via RTGS",results[0])
        newer=app.send_turn("one",self.turn("How about IMPS?",results[0]))
        with self.assertRaises(app.Problem) as err:
            app.send_turn("one",old)
        self.assertEqual(err.exception.status,409)
        self.assertEqual(len(newer["turns"]),2)

    def test_topic_boundaries_comparisons_and_rates(self):
        unsupported=answer("Can I apply for a gold loan at ICICI?",[],"")
        self.assertIn("couldn’t verify",unsupported["answer"])
        self.assertNotIn("housing",unsupported["answer"])
        for question,word in [("What is an FD?","fixed deposit"),("Set up net banking","internet banking"),
                              ("Personal loan eligibility at SBI","personal loan")]:
            with self.subTest(question=question):
                self.assertIn(word,answer(question,[],"")["sources"][0]["title"].lower())
        comparison=answer("Compare SBI and HDFC home loan documents",[],"")
        self.assertEqual({s["publisher"] for s in comparison["sources"]},{"State Bank of India","HDFC Bank"})
        first=answer("What is today's FD interest rate?",[],"")
        second=answer("SBI",[first],"")
        self.assertEqual(second["intent"],"deposit_rates")
        self.assertIn("deposit-rates",second["sources"][0]["url"])

    def test_missing_provider_falls_back(self):
        with patch.dict(os.environ,{"FINPATH_OFFLINE":"0","GROQ_API_KEY":"test"}), patch("llm_service.urlopen",side_effect=OSError("unavailable")):
            reply=answer("Trace a pending UPI payment",[],"")
        self.assertEqual(reply["mode"],"guide")
        self.assertTrue(reply["sources"])

    def test_rename_archive_and_restore(self):
        c = app.send_turn("owner", self.turn("What is NEFT?"))
        settings = {"id":c["id"], "title":"Transfers", "archived":True}
        with self.assertRaises(app.Problem):
            app.manage_chat("different owner",settings)
        archived = app.manage_chat("owner", settings)
        self.assertEqual(archived["turns"],c["turns"])
        self.assertEqual(archived["title"],"Transfers")
        restored = app.manage_chat("owner",dict(settings,archived=False))
        self.assertFalse(restored["archived"])

if __name__=="__main__":
    unittest.main()
