
import json
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


class GroqAgent:

    MAX_CONTENT_LENGTH = 1_000_000
    MAX_WORKFLOW_STEPS = 5

    def __init__(self, client=None, model="openai/gpt-oss-20b"):

        load_dotenv()

        if client is None:
            api_key = os.getenv("GROQ_API_KEY")

            if not api_key:
                raise ValueError(
                    "GROQ_API_KEY not found. Check your .env file."
                )

            client = Groq(api_key=api_key)

        self.client = client
        self.model = model

    def _validate_operation(self, operation):

        if not isinstance(operation, dict):
            raise ValueError("Operation must be a valid object.")

        required_fields = {
            "operation_type", "target", "content"
        }

        if set(operation.keys()) != required_fields:
            raise ValueError("Missing or unexpected operation fields.")

        operation_type = operation["operation_type"]
        target = operation["target"]
        content = operation["content"]

        if not isinstance(operation_type, str):
            raise ValueError("Invalid operation type.")

        operation_type = operation_type.lower()

        if operation_type not in ["create", "modify", "delete"]:
            raise ValueError("Unsupported operation type.")

        if not isinstance(target, str) or not target.strip():
            raise ValueError("Invalid target filename.")

        target = target.strip()
        target_path = Path(target)

        if (
            target_path.is_absolute()
            or ".." in target_path.parts
            or target in [".", ".."]
            or "\\" in target
            or "\x00" in target
        ):
            raise ValueError("Unsafe target path.")

        if not isinstance(content, str):
            raise ValueError("File content must be text.")

        if len(content) > self.MAX_CONTENT_LENGTH:
            raise ValueError("File content exceeds the allowed size.")

        if operation_type in ["create", "modify"] and not content:
            raise ValueError("File content is required.")

        if operation_type == "delete":
            content = None

        return {
            "operation_id": str(uuid.uuid4()),
            "operation_type": operation_type,
            "target": target,
            "content": content
        }

    def _get_operation_schema(self):

        return {
            "type": "object",
            "properties": {
                "operation_type": {
                    "type": "string",
                    "enum": ["create", "modify", "delete"]
                },
                "target": {
                    "type": "string",
                    "description": "Relative filename inside the sandbox"
                },
                "content": {
                    "type": "string",
                    "description": (
                        "Content for create or modify. "
                        "Empty string for delete."
                    )
                }
            },
            "required": [
                "operation_type",
                "target",
                "content"
            ],
            "additionalProperties": False
        }

    def _request_tool(self, instruction, tool_name, description, parameters):

        if not isinstance(instruction, str) or not instruction.strip():
            raise ValueError("Instruction cannot be empty.")

        tools = [
            {
                "type": "function",
                "function": {
                    "name": tool_name,
                    "description": description,
                    "parameters": parameters
                }
            }
        ]

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Convert user instructions into structured file "
                        "operations. Only create, modify, or delete files. "
                        "Never invent filenames or file content. "
                        "Do not execute operations. If the instruction "
                        "is ambiguous or lacks essential information, "
                        "do not call the function."
                    )
                },
                {
                    "role": "user",
                    "content": instruction
                }
            ],
            tools=tools,
            tool_choice="auto",
            parallel_tool_calls=False,
            temperature=0
        )

        message = response.choices[0].message

        if not message.tool_calls:
            raise ValueError(
                "The LLM could not generate a valid operation."
            )

        if len(message.tool_calls) != 1:
            raise ValueError("Unexpected number of tool calls.")

        tool_call = message.tool_calls[0]

        if tool_call.function.name != tool_name:
            raise ValueError("Unexpected function returned by the LLM.")

        try:
            return json.loads(tool_call.function.arguments)
        except (json.JSONDecodeError, TypeError):
            raise ValueError("Invalid JSON returned by the LLM.")

    def interpret_instruction(self, instruction):

        operation = self._request_tool(
            instruction,
            "submit_file_operation",
            "Generate one structured file operation.",
            self._get_operation_schema()
        )

        return self._validate_operation(operation)

    def interpret_workflow(self, instruction):

        parameters = {
            "type": "object",
            "properties": {
                "operations": {
                    "type": "array",
                    "items": self._get_operation_schema(),
                    "minItems": 1,
                    "maxItems": self.MAX_WORKFLOW_STEPS
                }
            },
            "required": ["operations"],
            "additionalProperties": False
        }

        workflow = self._request_tool(
            instruction,
            "submit_workflow",
            (
                "Convert the instruction into an ordered workflow "
                "containing up to five file operations."
            ),
            parameters
        )

        if not isinstance(workflow, dict):
            raise ValueError("Invalid workflow returned by the LLM.")

        if set(workflow.keys()) != {"operations"}:
            raise ValueError("Invalid workflow structure.")

        operations = workflow["operations"]

        if not isinstance(operations, list):
            raise ValueError("Workflow operations must be a list.")

        if not 1 <= len(operations) <= self.MAX_WORKFLOW_STEPS:
            raise ValueError("Workflow must contain between 1 and 5 steps.")

        return [
            self._validate_operation(operation)
            for operation in operations
        ]
