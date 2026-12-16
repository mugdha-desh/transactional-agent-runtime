from pathlib import Path
from src.operation import OperationRequest


class Sandbox:

    def __init__(self, root_dir="data"):
        self.root = Path(root_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def get_safe_path(self, target):
        path = (self.root / target).resolve()

        if not path.is_relative_to(self.root) or path == self.root:
            raise ValueError("Access outside sandbox is not allowed")

        return path

    def execute(self, request: OperationRequest):
        path = self.get_safe_path(request.target)

        if request.operation_type == "create":
            if path.exists():
                raise FileExistsError("File already exists")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(request.content or "")

        elif request.operation_type == "modify":
            if not path.is_file():
                raise FileNotFoundError("File does not exist")
            path.write_text(request.content or "")

        elif request.operation_type == "delete":
            if not path.is_file():
                raise FileNotFoundError("File does not exist")
            path.unlink()

        else:
            raise ValueError("Unsupported operation type")

        return f"{request.operation_type} operation successful"