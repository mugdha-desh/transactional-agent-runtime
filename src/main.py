
import uuid

from src.sandbox import Sandbox
from src.risk_classifier import RiskClassifier
from src.checkpoint_manager import CheckpointManager
from src.transaction_logger import TransactionLogger
from src.transaction_manager import TransactionManager
from src.simulated_agent import SimulatedAgent


def main():

    sandbox = Sandbox()

    classifier = RiskClassifier()

    checkpoint_manager = CheckpointManager(sandbox)

    logger = TransactionLogger()

    manager = TransactionManager(
        sandbox,
        classifier,
        checkpoint_manager,
        logger
    )

    agent = SimulatedAgent(manager)

    while True:

        print("\n===== TRANSACTIONAL AGENT RUNTIME =====")
        print("1. Create File")
        print("2. Modify File")
        print("3. Delete File")
        print("4. Exit")

        choice = input("\nEnter your choice: ")

        if choice == "4":
            print("Exiting Transactional Runtime.")
            break

        if choice not in ["1", "2", "3"]:
            print("Invalid choice. Try again.")
            continue

        filename = input("Enter filename: ")

        operation_types = {
            "1": "create",
            "2": "modify",
            "3": "delete"
        }

        operation_data = {
            "operation_id": str(uuid.uuid4()),
            "operation_type": operation_types[choice],
            "target": filename
        }

        if choice in ["1", "2"]:
            operation_data["content"] = input("Enter file content: ")

        result = agent.submit_operation(operation_data)

        if result["status"] == "APPROVAL_REQUIRED":

            print("\n===== APPROVAL REQUIRED =====")
            print("Risk Level:", result["risk"])
            print("Details:", result["message"])

            if result["risk"] == "MEDIUM":
                confirmation = input(
                    "Enter YES to approve this modification: "
                )
                approved = confirmation == "YES"

            else:
                confirmation = input(
                    "Type DELETE to approve this deletion: "
                )
                approved = confirmation == "DELETE"

            if approved:
                result = agent.submit_operation(
                    operation_data,
                    approved=True
                )
            else:
                result = {
                    "status": "REJECTED",
                    "risk": result["risk"],
                    "message": "User did not approve the operation."
                }

        print("\n===== TRANSACTION RESULT =====")
        print("Status:", result["status"])
        print("Risk Level:", result["risk"])
        print("Details:", result["message"])


if __name__ == "__main__":
    main()
