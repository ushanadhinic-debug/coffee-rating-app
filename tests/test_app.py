import os
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app  # noqa: E402


class CoffeeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "test.db")
        self.app = create_app({"DATABASE": self.db})
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def items(self, client=None):
        return (client or self.client).get("/items").get_json()

    def test_home_page_loads(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_seeded_with_4_to_6_coffees(self):
        items = self.items()
        self.assertTrue(4 <= len(items) <= 6)
        self.assertTrue(all(i["votes"] == 0 for i in items))

    def test_vote_adds_one_and_returns_item(self):
        first = self.items()[0]
        res = self.client.post(f"/items/{first['id']}/vote")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["votes"], 1)
        self.assertEqual(res.get_json()["name"], first["name"])

    def test_list_is_sorted_by_votes(self):
        ids = [i["id"] for i in self.items()]
        for _ in range(3):
            self.client.post(f"/items/{ids[2]}/vote")
        self.client.post(f"/items/{ids[1]}/vote")
        items = self.items()
        self.assertEqual(items[0]["id"], ids[2])
        self.assertEqual(items[1]["id"], ids[1])
        votes = [i["votes"] for i in items]
        self.assertEqual(votes, sorted(votes, reverse=True))

    def test_unknown_item_returns_404(self):
        res = self.client.post("/items/9999/vote")
        self.assertEqual(res.status_code, 404)
        self.assertIn("error", res.get_json())

    def test_non_numeric_id_returns_404(self):
        self.assertEqual(self.client.post("/items/abc/vote").status_code, 404)

    def test_vote_needs_post(self):
        item_id = self.items()[0]["id"]
        self.assertEqual(self.client.get(f"/items/{item_id}/vote").status_code, 405)

    def test_votes_survive_restart(self):
        item_id = self.items()[0]["id"]
        for _ in range(3):
            self.client.post(f"/items/{item_id}/vote")
        restarted = create_app({"DATABASE": self.db}).test_client()
        items = self.items(restarted)
        self.assertEqual(len(items), 6)  # not seeded twice
        self.assertEqual(items[0]["votes"], 3)

    def test_fast_repeated_votes_are_all_counted(self):
        item_id = self.items()[0]["id"]

        def worker():
            client = create_app({"DATABASE": self.db}).test_client()
            for _ in range(5):
                client.post(f"/items/{item_id}/vote")

        threads = [threading.Thread(target=worker) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        total = next(i for i in self.items() if i["id"] == item_id)["votes"]
        self.assertEqual(total, 50)


if __name__ == "__main__":
    unittest.main()
