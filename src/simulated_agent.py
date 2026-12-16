from src.operation import OperationRequest


class SimulatedAgent:

    def __init__(self, transaction_manager):
        self.transaction_manager = transaction_manager

    def submit_operation(self, operation_data, approved=False):

        request = OperationRequest(
            operation_id=operation_data["operation_id"],
            operation_type=operation_data["operation_type"],
            target=operation_data["target"],
            content=operation_data.get("content")
        )

        result = self.transaction_manager.execute_transaction(
            request,
            approved=approved
        )

        return result