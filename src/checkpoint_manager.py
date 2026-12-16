import shutil
import uuid
from pathlib import Path


class CheckpointManager:

    def __init__(self, sandbox, checkpoint_dir="checkpoints"):
        self.sandbox = sandbox
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self.checkpoints = {}

    def create_checkpoint(self, target):
        original_path = self.sandbox.get_safe_path(target)

        if not original_path.is_file():
            return None

        checkpoint_id = uuid.uuid4().hex
        backup_path = self.checkpoint_dir / checkpoint_id

        shutil.copy2(original_path, backup_path)

        self.checkpoints[checkpoint_id] = {
            "target": target,
            "backup_path": backup_path
        }

        return checkpoint_id

    def restore_checkpoint(self, checkpoint_id):
        if checkpoint_id not in self.checkpoints:
            raise ValueError("Checkpoint not found")

        checkpoint = self.checkpoints[checkpoint_id]

        original_path = self.sandbox.get_safe_path(
            checkpoint["target"]
        )

        original_path.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy2(checkpoint["backup_path"], original_path)

        return "File restored successfully"