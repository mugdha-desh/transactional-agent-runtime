
import json
import unittest
from unittest.mock import Mock

from src.llm_agent import GroqAgent


class TestGroqAgent(unittest.TestCase):

    def setUp(self):
        self.client = Mock()
        self.agent = GroqAgent(client=self.client)

    def mock_response(
        self,
        operation,
        function_name="submit_file_operation"
    ):

        tool_call = Mock()
        tool_call.function.name = function_name
        tool_call.function.arguments = json.dumps(operation)

        message = Mock()
        message.tool_calls = [tool_call]

        response = Mock()
        response.choices = [Mock(message=message)]

        self.client.chat.completions.create.return_value = response

    def test_successful_create_operation(self):

        self.mock_response({
            "operation_type": "create",
            "target": "report.txt",
            "content": "Hello from Groq"
        })

        result = self.agent.interpret_instruction("Create report.txt")

        self.assertEqual(result["operation_type"], "create")
        self.assertEqual(result["target"], "report.txt")
        self.assertEqual(result["content"], "Hello from Groq")
        self.assertTrue(result["operation_id"])

    def test_successful_delete_operation(self):

        self.mock_response({
            "operation_type": "delete",
            "target": "old.txt",
            "content": ""
        })

        result = self.agent.interpret_instruction("Delete old.txt")

        self.assertEqual(result["operation_type"], "delete")
        self.assertIsNone(result["content"])

    def test_reject_unsafe_path(self):

        self.mock_response({
            "operation_type": "create",
            "target": "../outside.txt",
            "content": "Unsafe content"
        })

        with self.assertRaises(ValueError):
            self.agent.interpret_instruction("Create a file")

    def test_reject_empty_instruction(self):

        with self.assertRaises(ValueError):
            self.agent.interpret_instruction("")

        self.client.chat.completions.create.assert_not_called()

    def test_reject_missing_tool_call(self):

        message = Mock()
        message.tool_calls = None

        response = Mock()
        response.choices = [Mock(message=message)]

        self.client.chat.completions.create.return_value = response

        with self.assertRaises(ValueError):
            self.agent.interpret_instruction("Do something")

    def test_reject_oversized_content(self):

        self.mock_response({
            "operation_type": "create",
            "target": "large.txt",
            "content": "A" * 1_000_001
        })

        with self.assertRaises(ValueError):
            self.agent.interpret_instruction("Create a large file")

    def test_reject_unexpected_operation_fields(self):

        self.mock_response({
            "operation_type": "create",
            "target": "report.txt",
            "content": "Hello",
            "extra": "unexpected"
        })

        with self.assertRaises(ValueError):
            self.agent.interpret_instruction("Create a report")

    def test_interpret_multiple_operations(self):

        self.mock_response(
            {
                "operations": [
                    {
                        "operation_type": "create",
                        "target": "report.txt",
                        "content": "Project Report"
                    },
                    {
                        "operation_type": "create",
                        "target": "summary.txt",
                        "content": "Project Summary"
                    }
                ]
            },
            function_name="submit_workflow"
        )

        result = self.agent.interpret_workflow(
            "Create a report and a summary file"
        )

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["operation_type"], "create")
        self.assertEqual(result[0]["target"], "report.txt")
        self.assertEqual(result[1]["target"], "summary.txt")
        self.assertTrue(result[0]["operation_id"])
        self.assertTrue(result[1]["operation_id"])

    def test_reject_workflow_with_too_many_operations(self):

        operations = [
            {
                "operation_type": "create",
                "target": f"file{i}.txt",
                "content": "Test"
            }
            for i in range(6)
        ]

        self.mock_response(
            {"operations": operations},
            function_name="submit_workflow"
        )

        with self.assertRaises(ValueError):
            self.agent.interpret_workflow(
                "Create six files"
            )


if __name__ == "__main__":
    unittest.main()
