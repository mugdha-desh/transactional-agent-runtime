
from src.risk_classifier import RiskClassifier
from src.checkpoint_manager import CheckpointManager
from src.sandbox import Sandbox
from src.transaction_logger import TransactionLogger
from src.risk_policy import RiskPolicy


class TransactionManager:

    def __init__(self, sandbox, classifier, checkpoint_manager, logger):
        self.sandbox = sandbox
        self.classifier = classifier
        self.checkpoint_manager = checkpoint_manager
        self.logger = logger
        self.risk_policy = RiskPolicy()

    def execute_transaction(self, request, approved=False):

        risk_level = self.classifier.classify(request)

        decision = self.risk_policy.evaluate(
            risk_level,
            approved
        )

        if not decision["allowed"]:

            status = (
                "APPROVAL_REQUIRED"
                if decision["approval_required"]
                else "BLOCKED"
            )

            transaction_result = {
                "status": status,
                "risk": risk_level,
                "message": decision["message"]
            }

            self.logger.log_transaction(request, transaction_result)

            return transaction_result

        checkpoint_id = None

        try:

            if request.operation_type in ["modify", "delete"]:

                checkpoint_id = self.checkpoint_manager.create_checkpoint(
                    request.target,
                    request.operation_id
                )

            result = self.sandbox.execute(request)

            # Mark the checkpoint committed after successful execution
            if checkpoint_id is not None:
                self.checkpoint_manager.commit_checkpoint(checkpoint_id)

            transaction_result = {
                "status": "SUCCESS",
                "risk": risk_level,
                "message": result
            }

        except Exception as error:

            if checkpoint_id is not None:

                try:
                    self.checkpoint_manager.restore_checkpoint(
                        checkpoint_id
                    )

                    transaction_result = {
                        "status": "ROLLED_BACK",
                        "risk": risk_level,
                        "message": str(error)
                    }

                except Exception as recovery_error:

                    transaction_result = {
                        "status": "RECOVERY_FAILED",
                        "risk": risk_level,
                        "message": str(recovery_error)
                    }

            else:

                transaction_result = {
                    "status": "FAILED",
                    "risk": risk_level,
                    "message": str(error)
                }

        self.logger.log_transaction(request, transaction_result)

        return transaction_result
