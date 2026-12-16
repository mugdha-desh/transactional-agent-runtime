
import tempfile
import unittest
import sqlite3
from pathlib import Path

from src.operation import OperationRequest
from src.risk_classifier import RiskClassifier
from src.sandbox import Sandbox
from src.checkpoint_manager import CheckpointManager
from src.transaction_logger import TransactionLogger
from src.transaction_manager import TransactionManager


class TestTransactionManager(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self.sandbox = Sandbox(self.root / "data")

        self.checkpoint_manager = CheckpointManager(
            self.sandbox,
            self.root / "checkpoints",
            self.root / "transactions.db"
        )

        self.classifier = RiskClassifier()

        self.logger = TransactionLogger(
            self.root / "transactions.db"
        )

        self.manager = TransactionManager(
            self.sandbox,
            self.classifier,
            self.checkpoint_manager,
            self.logger
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_successful_create_and_logging(self):

        request = OperationRequest(
            operation_id="TEST001",
            operation_type="create",
            target="sample.txt",
            content="Hello Transaction"
        )

        result = self.manager.execute_transaction(request)

        self.assertEqual(result["status"], "SUCCESS")

        file_path = self.root / "data" / "sample.txt"

        self.assertTrue(file_path.exists())
        self.assertEqual(file_path.read_text(), "Hello Transaction")

        transactions = self.logger.get_all_transactions()

        self.assertEqual(len(transactions), 1)
        self.assertEqual(transactions[0]["operation_id"], "TEST001")
        self.assertEqual(transactions[0]["status"], "SUCCESS")

    def test_rollback_after_execution_failure(self):

        file_path = self.root / "data" / "sample.txt"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text("Original Content")

        original_execute = self.sandbox.execute

        def execute_then_fail(request):
            original_execute(request)
            raise RuntimeError("Simulated failure")

        self.sandbox.execute = execute_then_fail

        request = OperationRequest(
            operation_id="TEST002",
            operation_type="modify",
            target="sample.txt",
            content="Modified Content"
        )

        result = self.manager.execute_transaction(
            request,
            approved=True
        )

        self.assertEqual(result["status"], "ROLLED_BACK")
        self.assertEqual(file_path.read_text(), "Original Content")

        transactions = self.logger.get_all_transactions()

        self.assertEqual(len(transactions), 1)
        self.assertEqual(transactions[0]["operation_id"], "TEST002")
        self.assertEqual(transactions[0]["status"], "ROLLED_BACK")

    def test_rollback_after_delete_failure(self):

        file_path = self.root / "data" / "important.txt"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text("Important Data")

        original_execute = self.sandbox.execute

        def delete_then_fail(request):
            original_execute(request)
            raise RuntimeError("Simulated deletion failure")

        self.sandbox.execute = delete_then_fail

        request = OperationRequest(
            operation_id="TEST003",
            operation_type="delete",
            target="important.txt"
        )

        result = self.manager.execute_transaction(
            request,
            approved=True
        )

        self.assertEqual(result["status"], "ROLLED_BACK")
        self.assertTrue(file_path.exists())
        self.assertEqual(file_path.read_text(), "Important Data")

        transactions = self.logger.get_all_transactions()

        self.assertEqual(len(transactions), 1)
        self.assertEqual(transactions[0]["operation_id"], "TEST003")
        self.assertEqual(transactions[0]["status"], "ROLLED_BACK")

    def test_pending_checkpoint_recovers_after_manager_restart(self):

        file_path = self.root / "data" / "persistent.txt"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text("Original Content")

        checkpoint_id = self.checkpoint_manager.create_checkpoint(
            "persistent.txt",
            "TEST004"
        )

        file_path.write_text("Modified Content")

        # Simulate application restart by creating a new manager
        restarted_manager = CheckpointManager(
            self.sandbox,
            self.root / "checkpoints",
            self.root / "transactions.db"
        )

        self.assertEqual(
            file_path.read_text(),
            "Original Content"
        )

        self.assertEqual(
            restarted_manager.recovery_results[0]["checkpoint_id"],
            checkpoint_id
        )

        self.assertEqual(
            restarted_manager.recovery_results[0]["status"],
            "ROLLED_BACK"
        )

        with sqlite3.connect(self.root / "transactions.db") as connection:

            row = connection.execute("""
                SELECT status FROM checkpoints
                WHERE checkpoint_id = ?
            """, (checkpoint_id,)).fetchone()

        self.assertEqual(row[0], "ROLLED_BACK")


if __name__ == "__main__":
    unittest.main()
