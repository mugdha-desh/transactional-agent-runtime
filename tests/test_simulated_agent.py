
import tempfile
import unittest
from pathlib import Path

from src.sandbox import Sandbox
from src.risk_classifier import RiskClassifier
from src.checkpoint_manager import CheckpointManager
from src.transaction_logger import TransactionLogger
from src.transaction_manager import TransactionManager
from src.simulated_agent import SimulatedAgent


class TestSimulatedAgent(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        sandbox = Sandbox(self.root / "data")

        checkpoint_manager = CheckpointManager(
            sandbox,
            self.root / "checkpoints",
            self.root / "transactions.db"
        )

        classifier = RiskClassifier()

        logger = TransactionLogger(
            self.root / "transactions.db"
        )

        manager = TransactionManager(
            sandbox,
            classifier,
            checkpoint_manager,
            logger
        )

        self.agent = SimulatedAgent(manager)
        self.sandbox = sandbox
        self.logger = logger

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_agent_submits_create_operation(self):

        operation_data = {
            "operation_id": "AGENT001",
            "operation_type": "create",
            "target": "agent_report.txt",
            "content": "Created by simulated agent"
        }

        result = self.agent.submit_operation(operation_data)

        self.assertEqual(result["status"], "SUCCESS")

        file_path = self.root / "data" / "agent_report.txt"

        self.assertTrue(file_path.exists())

        self.assertEqual(
            file_path.read_text(),
            "Created by simulated agent"
        )

        transactions = self.logger.get_all_transactions()

        self.assertEqual(len(transactions), 1)
        self.assertEqual(
            transactions[0]["operation_id"],
            "AGENT001"
        )


if __name__ == "__main__":
    unittest.main()
