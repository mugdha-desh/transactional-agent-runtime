
import uuid

from src.sandbox import Sandbox
from src.risk_classifier import RiskClassifier
from src.checkpoint_manager import CheckpointManager
from src.transaction_logger import TransactionLogger
from src.transaction_manager import TransactionManager
from src.simulated_agent import SimulatedAgent
from src.llm_agent import GroqAgent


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

    llm = GroqAgent()

    print("\n===== TRANSACTIONAL AGENT RUNTIME =====")
    print("Powered by Groq LLM")
    print("Enter natural-language instructions.")
    print("Type EXIT to quit.")

    if checkpoint_manager.recovery_results:
        print("\n===== STARTUP RECOVERY =====")

        for recovery in checkpoint_manager.recovery_results:
            print(
                "Checkpoint:",
                recovery["checkpoint_id"],
                "| Status:",
                recovery["status"]
            )

    while True:

        instruction = input("\nEnter your instruction: ").strip()

        if instruction.upper() == "EXIT":
            print("Exiting Transactional Runtime.")
            break

        if not instruction:
            print("Please enter an instruction.")
            continue

        try:

            # Step 1: Convert natural language into a structured operation
            operation_data = llm.interpret_instruction(instruction)

            print("\n===== LLM GENERATED OPERATION =====")
            print("Operation:", operation_data["operation_type"])
            print("Target:", operation_data["target"])

            if operation_data["operation_type"] != "delete":
                print("Content:", operation_data["content"])

            # Step 2: Submit operation to the transactional safety layer
            result = agent.submit_operation(operation_data)

            # Step 3: Request approval when required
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

            # Step 4: Display final transaction result
            print("\n===== TRANSACTION RESULT =====")
            print("Status:", result["status"])
            print("Risk Level:", result["risk"])
            print("Details:", result["message"])

        except Exception as error:

            print("\n===== LLM / EXECUTION ERROR =====")
            print("Details:", str(error))


if __name__ == "__main__":
    main()
