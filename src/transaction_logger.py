import sqlite3
from pathlib import Path


class TransactionLogger:

    def __init__(self, db_path="data/transactions.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.create_table()

    def create_table(self):
        with sqlite3.connect(self.db_path) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    operation_id TEXT,
                    operation_type TEXT,
                    target TEXT,
                    risk_level TEXT,
                    status TEXT,
                    details TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def log_transaction(self, request, result):
        with sqlite3.connect(self.db_path) as connection:
            connection.execute("""
                INSERT INTO transactions (
                    operation_id,
                    operation_type,
                    target,
                    risk_level,
                    status,
                    details
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                request.operation_id,
                request.operation_type,
                request.target,
                result["risk"],
                result["status"],
                result["message"]
            ))

    def get_all_transactions(self):
        with sqlite3.connect(self.db_path) as connection:
            connection.row_factory = sqlite3.Row

            rows = connection.execute("""
                SELECT * FROM transactions ORDER BY id
            """).fetchall()

            return [dict(row) for row in rows]