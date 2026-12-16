
import shutil
import sqlite3
import uuid
from pathlib import Path


class CheckpointManager:

    def __init__(
        self,
        sandbox,
        checkpoint_dir="checkpoints",
        db_path="data/transactions.db"
    ):
        self.sandbox = sandbox

        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.create_table()

        # Automatically recover unfinished transactions on startup
        self.recovery_results = self.recover_pending_checkpoints()

    def create_table(self):

        with sqlite3.connect(self.db_path) as connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS checkpoints (
                    checkpoint_id TEXT PRIMARY KEY,
                    operation_id TEXT,
                    target TEXT NOT NULL,
                    backup_path TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    restored INTEGER DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'PENDING'
                )
            """)

            # Migrate existing databases without deleting old records
            columns = {
                row[1]
                for row in connection.execute(
                    "PRAGMA table_info(checkpoints)"
                )
            }

            if "operation_id" not in columns:
                connection.execute("""
                    ALTER TABLE checkpoints
                    ADD COLUMN operation_id TEXT
                """)

            if "status" not in columns:
                connection.execute("""
                    ALTER TABLE checkpoints
                    ADD COLUMN status TEXT NOT NULL DEFAULT 'COMMITTED'
                """)

    def create_checkpoint(self, target, operation_id=None):

        original_path = self.sandbox.get_safe_path(target)

        if not original_path.is_file():
            return None

        checkpoint_id = uuid.uuid4().hex
        backup_path = self.checkpoint_dir / checkpoint_id

        shutil.copy2(original_path, backup_path)

        try:
            with sqlite3.connect(self.db_path) as connection:

                connection.execute("""
                    INSERT INTO checkpoints (
                        checkpoint_id,
                        operation_id,
                        target,
                        backup_path,
                        status
                    )
                    VALUES (?, ?, ?, ?, 'PENDING')
                """, (
                    checkpoint_id,
                    operation_id,
                    target,
                    str(backup_path)
                ))

        except Exception:
            backup_path.unlink(missing_ok=True)
            raise

        return checkpoint_id

    def restore_checkpoint(self, checkpoint_id):

        with sqlite3.connect(self.db_path) as connection:

            connection.row_factory = sqlite3.Row

            checkpoint = connection.execute("""
                SELECT * FROM checkpoints
                WHERE checkpoint_id = ?
            """, (checkpoint_id,)).fetchone()

        if checkpoint is None:
            raise ValueError("Checkpoint not found")

        backup_path = Path(checkpoint["backup_path"])

        if not backup_path.is_file():
            raise FileNotFoundError(
                "Checkpoint backup file not found"
            )

        original_path = self.sandbox.get_safe_path(
            checkpoint["target"]
        )

        original_path.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy2(backup_path, original_path)

        with sqlite3.connect(self.db_path) as connection:

            connection.execute("""
                UPDATE checkpoints
                SET restored = 1,
                    status = 'ROLLED_BACK'
                WHERE checkpoint_id = ?
            """, (checkpoint_id,))

        return "File restored successfully"

    def commit_checkpoint(self, checkpoint_id):

        with sqlite3.connect(self.db_path) as connection:

            cursor = connection.execute("""
                UPDATE checkpoints
                SET status = 'COMMITTED'
                WHERE checkpoint_id = ?
            """, (checkpoint_id,))

            if cursor.rowcount == 0:
                raise ValueError("Checkpoint not found")

    def recover_pending_checkpoints(self):

        with sqlite3.connect(self.db_path) as connection:

            rows = connection.execute("""
                SELECT checkpoint_id
                FROM checkpoints
                WHERE status = 'PENDING'
            """).fetchall()

        recovery_results = []

        for row in rows:

            checkpoint_id = row[0]

            try:
                self.restore_checkpoint(checkpoint_id)

                recovery_results.append({
                    "checkpoint_id": checkpoint_id,
                    "status": "ROLLED_BACK"
                })

            except Exception as error:

                recovery_results.append({
                    "checkpoint_id": checkpoint_id,
                    "status": "RECOVERY_FAILED",
                    "message": str(error)
                })

        return recovery_results
