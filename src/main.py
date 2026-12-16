
from src.sandbox import Sandbox
from src.risk_classifier import RiskClassifier
from src.checkpoint_manager import CheckpointManager
from src.transaction_logger import TransactionLogger
from src.transaction_manager import TransactionManager
from src.simulated_agent import SimulatedAgent
from src.llm_agent import GroqAgent
from src.workflow_manager import WorkflowManager


def request_approval(result, operation):

    print("\n===== APPROVAL REQUIRED =====")
    print("Operation:", operation["operation_type"])
    print("Target:", operation["target"])
    print("Risk Level:", result["risk"])
    print("Details:", result["message"])

    if result["risk"] == "MEDIUM":
        confirmation = input(
            "Enter YES to approve this modification: "
        )
        return confirmation == "YES"

    confirmation = input(
        "Type DELETE to approve this deletion: "
    )

    return confirmation == "DELETE"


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

    workflow_manager = WorkflowManager(
        agent,
        sandbox,
        checkpoint_manager
    )

    print("\n===== TRANSACTIONAL AGENT RUNTIME =====")
    print("Powered by Groq LLM")
    print("Multi-step workflow execution enabled.")
    print("Maximum operations per workflow: 5")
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

            # Step 1: Generate an ordered workflow using Groq
            operations = llm.interpret_workflow(instruction)

            print("\n===== GENERATED WORKFLOW =====")
            print("Total operations:", len(operations))

            for index, operation in enumerate(operations, start=1):

                print(f"\nStep {index}")
                print("Operation:", operation["operation_type"])
                print("Target:", operation["target"])

                if operation["content"] is not None:
                    print("Content:", operation["content"])

            # Step 2: Execute the workflow through the safety layer
            result = workflow_manager.execute_workflow(
                operations,
                approval_handler=request_approval
            )

            # Step 3: Display transaction results
            print("\n===== WORKFLOW RESULT =====")
            print("Status:", result["status"])
            print("Completed Steps:", result["completed_steps"])
            print("Details:", result["message"])

            print("\n===== STEP RESULTS =====")

            for step in result["step_results"]:

                print(
                    "Step", step["step"],
                    "|", step["target"],
                    "|", step["status"]
                )

            if result["rollback_results"]:

                print("\n===== ROLLBACK RESULTS =====")

                for rollback in result["rollback_results"]:

                    print(
                        rollback["target"],
                        "|",
                        rollback["status"]
                    )

        except Exception as error:

            print("\n===== LLM / WORKFLOW ERROR =====")
            print("Details:", str(error))


if __name__ == "__main__":
    main()
