"""Offline tests for the dashboard bridge, using a fake core runtime."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from src.api import Runtime, create_app


class TestDashboardAPI(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "transactions.db"
        with sqlite3.connect(self.db) as conn:
            conn.execute("CREATE TABLE transactions (operation_id TEXT, operation_type TEXT, target TEXT, risk TEXT, status TEXT, message TEXT)")
            conn.execute("INSERT INTO transactions VALUES ('demo', 'create', 'report.txt', 'LOW', 'SUCCESS', 'Created')")
        self.executions = []
        self.operations = [
            {"operation_id": "one", "operation_type": "create", "target": "note.txt", "content": "hello"},
            {"operation_id": "two", "operation_type": "delete", "target": "old.txt", "content": None},
        ]

        def execute(operations, approval_handler):
            assert approval_handler({}, operations[1])
            self.executions.append(operations)
            return {"status": "SUCCESS", "completed_steps": len(operations),
                    "message": "Completed", "step_results": [], "rollback_results": []}

        self.rt = Runtime(
            SimpleNamespace(interpret_workflow=lambda instruction: self.operations),
            SimpleNamespace(execute_workflow=execute),
            SimpleNamespace(db_path=self.db, recovery_results=[]),
            SimpleNamespace(db_path=self.db),
        )
        self.client = TestClient(create_app(lambda: self.rt))

    def tearDown(self):
        self.client.close()
        self.temp.cleanup()

    def preview(self):
        response = self.client.post("/api/workflows/preview", json={"instruction": "Create then delete"})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_dashboard_and_static_assets(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/app.js").status_code, 200)
        result = self.client.get("/api/dashboard").json()
        self.assertEqual(result["counts"]["SUCCESS"], 1)
        self.assertEqual(result["transactions"][0]["target"], "report.txt")

    def test_preview_never_executes(self):
        p = self.preview()
        self.assertEqual([op["risk"] for op in p["operations"]], ["LOW", "HIGH"])
        self.assertEqual(self.executions, [])

    def test_approval_and_confirmation_are_required(self):
        p = self.preview()
        body = {"workflow_id": p["workflow_id"], "approved_operation_ids": []}
        self.assertEqual(self.client.post("/api/workflows/execute", json=body).status_code, 400)
        body["approved_operation_ids"] = ["two"]
        self.assertEqual(self.client.post("/api/workflows/execute", json=body).status_code, 400)
        body["delete_confirmation"] = "DELETE"
        self.assertEqual(self.client.post("/api/workflows/execute", json=body).status_code, 200)
        self.assertEqual(self.executions, [self.operations])
        self.assertEqual(self.client.post("/api/workflows/execute", json=body).status_code, 404)

    def test_discard_prevents_execution(self):
        p = self.preview()
        wid = p["workflow_id"]
        self.assertEqual(self.client.delete("/api/workflows/preview/" + wid).status_code, 200)
        self.assertEqual(self.client.post("/api/workflows/execute", json={
            "workflow_id": wid, "approved_operation_ids": ["two"], "delete_confirmation": "DELETE"}).status_code, 404)
        self.assertEqual(self.executions, [])

    def test_foreign_origin_rejected(self):
        response = self.client.post("/api/workflows/preview", json={"instruction": "Create"},
                                    headers={"origin": "https://untrusted.example"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.executions, [])


if __name__ == "__main__":
    unittest.main()
