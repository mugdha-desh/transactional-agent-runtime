
import tempfile
import unittest
from pathlib import Path

from src.sandbox import Sandbox
from src.risk_classifier import RiskClassifier
from src.checkpoint_manager import CheckpointManager
from src.transaction_logger import TransactionLogger
from src.transaction_manager import TransactionManager
from src.simulated_agent import SimulatedAgent
from src.workflow_manager import WorkflowManager


class TestWorkflowManager(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self.sandbox = Sandbox(self.root / "data")

        self.checkpoint_manager = CheckpointManager(
            self.sandbox,
            self.root / "checkpoints",
            self.root / "transactions.db"
        )

        self.logger = TransactionLogger(
            self.root / "transactions.db"
        )

        self.manager = TransactionManager(
            self.sandbox,
            RiskClassifier(),
            self.checkpoint_manager,
            self.logger
        )

        self.agent = SimulatedAgent(self.manager)

        self.workflow = WorkflowManager(
            self.agent,
            self.sandbox,
            self.checkpoint_manager
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_successful_multi_step_workflow(self):

        operations = [
            {
                "operation_id": "WF001",
                "operation_type": "create",
                "target": "report.txt",
                "content": "Project Report"
            },
            {
                "operation_id": "WF002",
                "operation_type": "create",
                "target": "summary.txt",
                "content": "Project Summary"
            }
        ]

        result = self.workflow.execute_workflow(
            operations,
            approval_handler=lambda result, operation: True
        )

        self.assertEqual(result["status"], "SUCCESS")
        self.assertEqual(result["completed_steps"], 2)

        self.assertTrue(
            (self.root / "data" / "report.txt").exists()
        )

        self.assertTrue(
            (self.root / "data" / "summary.txt").exists()
        )

    def test_rollback_created_file_after_later_failure(self):

        operations = [
            {
                "operation_id": "WF003",
                "operation_type": "create",
                "target": "temporary.txt",
                "content": "Temporary Data"
            },
            {
                "operation_id": "WF004",
                "operation_type": "modify",
                "target": "missing.txt",
                "content": "New Content"
            }
        ]

        result = self.workflow.execute_workflow(
            operations,
            approval_handler=lambda result, operation: True
        )

        self.assertEqual(result["status"], "ROLLED_BACK")

        self.assertFalse(
            (self.root / "data" / "temporary.txt").exists()
        )

        self.assertEqual(
            result["rollback_results"][0]["status"],
            "ROLLED_BACK"
        )

    def test_rollback_modified_file_after_later_failure(self):

        file_path = self.root / "data" / "important.txt"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text("Original Content")

        operations = [
            {
                "operation_id": "WF005",
                "operation_type": "modify",
                "target": "important.txt",
                "content": "Modified Content"
            },
            {
                "operation_id": "WF006",
                "operation_type": "create",
                "target": "important.txt",
                "content": "Duplicate File"
            }
        ]

        result = self.workflow.execute_workflow(
            operations,
            approval_handler=lambda result, operation: True
        )

        self.assertEqual(result["status"], "ROLLED_BACK")

        self.assertEqual(
            file_path.read_text(),
            "Original Content"
        )

        self.assertEqual(
            result["rollback_results"][0]["status"],
            "ROLLED_BACK"
        )


if __name__ == "__main__":
    unittest.main()
