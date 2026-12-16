from dataclasses import dataclass
from typing import Optional


@dataclass
class OperationRequest:
    operation_id: str
    operation_type: str
    target: str
    content: Optional[str] = None