"""The examples given to MCP clients must be calls the tools accept."""

import ast
import json
import re
from pathlib import Path

import pytest

from oscmcp.server import server

PROMPTS = Path(__file__).resolve().parents[1] / "assets" / "prompts"


def _calls():
    for example in json.loads((PROMPTS / "examples.json").read_text("utf-8")):
        yield example["name"], example["tool"], example["arguments"]
    for page in PROMPTS.glob("*.md"):
        for number, line in enumerate(page.read_text("utf-8").splitlines(), 1):
            for text in re.findall(r'\b\w+_manager\(operation="[^)]*\)', line):
                call = ast.parse(text, mode="eval").body
                arguments = {k.arg: ast.literal_eval(k.value) for k in call.keywords}
                yield f"{page.name}:{number}", call.func.id, arguments


@pytest.fixture
async def schemas():
    return {tool.name: tool.parameters for tool in await server.list_tools()}


async def test_examples_match_the_tool_schemas(schemas):
    problems = []
    for name, tool, arguments in _calls():
        if tool not in schemas:
            problems.append(f"{name}: no tool {tool}")
            continue
        properties = schemas[tool]["properties"]
        problems += [f"{name}: {tool} has no argument {a}" for a in arguments if a not in properties]
        problems += [f"{name}: missing {r}" for r in schemas[tool].get("required", []) if r not in arguments]
        operations = re.findall(r'^- "(\w+)"', properties.get("operation", {}).get("description", ""), re.M)
        if operations and arguments.get("operation") not in operations:
            problems.append(f"{name}: {tool} has no operation {arguments.get('operation')}")
    assert not problems, "\n".join(problems)
