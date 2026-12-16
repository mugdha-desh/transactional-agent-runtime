
import sqlite3


class WorkflowManager:

    def __init__(self, agent, sandbox, checkpoint_manager):

        self.agent = agent
        self.sandbox = sandbox
        self.checkpoint_manager = checkpoint_manager

    def execute_workflow(self, operations, approval_handler):

        if not isinstance(operations, list):
            raise ValueError("Workflow must be a list.")

        if not 1 <= len(operations) <= 5:
            raise ValueError("Workflow must contain 1 to 5 operations.")

        completed_operations = []
        step_results = []

        for index, operation in enumerate(operations, start=1):

            result = self.agent.submit_operation(operation)

            if result["status"] == "APPROVAL_REQUIRED":

                approved = approval_handler(result, operation)

                if approved:
                    result = self.agent.submit_operation(
                        operation,
                        approved=True
                    )
                else:
                    result = {
                        "status": "REJECTED",
                        "risk": result["risk"],
                        "message": "User rejected the operation."
                    }

            step_results.append({
                "step": index,
                "operation_id": operation["operation_id"],
                "target": operation["target"],
                "status": result["status"],
                "message": result["message"]
            })

            if result["status"] != "SUCCESS":

                rollback_results = self.rollback_workflow(
                    completed_operations
                )

                rollback_failed = any(
                    item["status"] == "RECOVERY_FAILED"
                    for item in rollback_results
                )

                if rollback_failed:
                    final_status = "RECOVERY_FAILED"

                elif completed_operations:
                    final_status = "ROLLED_BACK"

                else:
                    final_status = result["status"]

                return {
                    "status": final_status,
                    "completed_steps": len(completed_operations),
                    "step_results": step_results,
                    "rollback_results": rollback_results,
                    "message": (
                        f"Workflow stopped at step {index}: "
                        f"{result['message']}"
                    )
                }

            completed_operations.append(operation)

        return {
            "status": "SUCCESS",
            "completed_steps": len(completed_operations),
            "step_results": step_results,
            "rollback_results": [],
            "message": "All workflow operations completed successfully."
        }

    def rollback_workflow(self, operations):

        rollback_results = []

        for operation in reversed(operations):

            try:
                self.rollback_operation(operation)

                rollback_results.append({
                    "operation_id": operation["operation_id"],
                    "target": operation["target"],
                    "status": "ROLLED_BACK"
                })

            except Exception as error:

                rollback_results.append({
                    "operation_id": operation["operation_id"],
                    "target": operation["target"],
                    "status": "RECOVERY_FAILED",
                    "message": str(error)
                })

        return rollback_results

    def rollback_operation(self, operation):

        operation_type = operation["operation_type"]
        target = operation["target"]

        if operation_type == "create":

            file_path = self.sandbox.get_safe_path(target)

            if file_path.is_file():
                file_path.unlink()

            elif file_path.exists():
                raise ValueError("Created target is not a regular file.")

            return

        if operation_type in ["modify", "delete"]:

            with sqlite3.connect(
                self.checkpoint_manager.db_path
            ) as connection:

                row = connection.execute("""
                    SELECT checkpoint_id
                    FROM checkpoints
                    WHERE operation_id = ?
                    ORDER BY rowid DESC
                    LIMIT 1
                """, (operation["operation_id"],)).fetchone()

            if row is None:
                raise ValueError(
                    "Checkpoint not found for operation."
                )

            self.checkpoint_manager.restore_checkpoint(row[0])
            return

        raise ValueError("Unsupported operation during rollback.")
