from src.operation import OperationRequest


class RiskClassifier:

    def classify(self, request: OperationRequest) -> str:

        if request.operation_type == "create":
            return "LOW"

        elif request.operation_type == "modify":
            return "MEDIUM"

        elif request.operation_type == "delete":
            return "HIGH"

        else:
            return "UNKNOWN"