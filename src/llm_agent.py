
import json
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


class GroqAgent:

    MAX_CONTENT_LENGTH = 1_000_000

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

    def interpret_instruction(self, instruction):

        if not isinstance(instruction, str) or not instruction.strip():
            raise ValueError("Instruction cannot be empty.")

        tools = [
            {
                "type": "function",
                "function": {
                    "name": "submit_file_operation",
                    "description": (
                        "Convert the user's instruction into a file "
                        "operation. Never execute it."
                    ),
                    "parameters": {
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
                                    "File content for create or modify. "
                                    "Use an empty string for delete."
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
                }
            }
        ]

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Convert user instructions into file operations. "
                        "Only create, modify, or delete files. "
                        "Do not invent filenames or file content. "
                        "If the instruction is ambiguous or missing "
                        "essential information, do not call the function. "
                        "Never execute operations yourself."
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
                "The LLM could not generate a valid file operation."
            )

        if len(message.tool_calls) != 1:
            raise ValueError("Only one operation is allowed per request.")

        tool_call = message.tool_calls[0]

        if tool_call.function.name != "submit_file_operation":
            raise ValueError("Unexpected function returned by the LLM.")

        try:
            operation = json.loads(tool_call.function.arguments)
        except (json.JSONDecodeError, TypeError):
            raise ValueError("Invalid operation returned by the LLM.")

        if not isinstance(operation, dict):
            raise ValueError("Operation must be a valid object.")

        required_fields = {
            "operation_type",
            "target",
            "content"
        }

        if set(operation.keys()) != required_fields:
            raise ValueError("Operation contains missing or unexpected fields.")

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

        # Reject absolute paths and directory traversal attempts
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
