
class RiskPolicy:

    def evaluate(self, risk_level, approved=False):

        if risk_level == "LOW":
            return {
                "allowed": True,
                "approval_required": False,
                "message": "Low-risk operation approved automatically."
            }

        elif risk_level == "MEDIUM":
            if approved:
                return {
                    "allowed": True,
                    "approval_required": True,
                    "message": "Medium-risk operation approved by user."
                }

            return {
                "allowed": False,
                "approval_required": True,
                "message": "User approval required for medium-risk operation."
            }

        elif risk_level == "HIGH":
            if approved:
                return {
                    "allowed": True,
                    "approval_required": True,
                    "message": "High-risk operation explicitly approved."
                }

            return {
                "allowed": False,
                "approval_required": True,
                "message": "High-risk operation blocked pending explicit approval."
            }

        else:
            return {
                "allowed": False,
                "approval_required": False,
                "message": "Unknown risk level. Operation blocked."
            }
