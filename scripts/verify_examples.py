#!/usr/bin/env python3
"""Verify ForAgent examples and recipes without secrets or live service calls.

Checks:
1. Python syntax and import structure across all examples and recipes.
2. JSON and YAML syntax (including n8n workflow structure and OpenAPI spec).
3. Markdown relative links and local heading anchors across all docs.
4. Official ForAgent service URLs (https://foragent.io / https://foragent.io/mcp).
5. No hard-coded ForAgent number in any example, recipe, guide or README.
6. The current ForAgent icon, and no price or call limit in a page: both change on foragent.io first.
7. Mocked Python example execution with hard outbound socket blocking (0 live calls):
   the safe default run, a run with a target, and a blank or malformed target.
8. Negative mutation self-test proving broken files fail loudly (--self-test).
"""

from __future__ import annotations

import argparse
import ast
import asyncio
import contextlib
import copy
import functools
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import types
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
import base64

import yaml


CURRENT_ICON_SHA256 = "7934644f9b92c853b70f2d8fe9ad9483cd9d3f6b1a165582174b2b07913718b2"
# Directories link these addresses, so both files stay.
LINKED_ICONS = ("foragent-icon-400.png", "foragent-icon-512.png")
OFFICIAL_MCP_URL = "https://foragent.io/mcp"
OFFICIAL_HOST = "foragent.io"
OFFICIAL_OWNERS = ("sjksystems",)
OFFICIAL_REPOS = ("foragent-examples", "foragent-skills")
MCPHUB_LISTING_URL = "https://www.mcphub.app/registry"
EXPECTED_EXAMPLES = [
    "claude-agent-sdk",
    "crewai",
    "langgraph",
    "mastra",
    "mcp-clients",
    "n8n",
    "openai-agents-sdk",
    "pydantic-ai",
    "vercel-ai-sdk",
]
EXPECTED_RECIPES = [
    "claude-codex-review",
    "fe-be-api-contract",
    "mac-windows-build-check",
    "mcphub-per-user-oauth",
]
FRAMEWORK_CODE_EXAMPLES = [
    "examples/claude-agent-sdk/index.ts",
    "examples/crewai/main.py",
    "examples/langgraph/main.py",
    "examples/mastra/index.ts",
    "examples/n8n/workflow.json",
    "examples/openai-agents-sdk/main.py",
    "examples/pydantic-ai/main.py",
    "examples/vercel-ai-sdk/index.ts",
]

SAFE_TOOLS = ["foragent_doctor", "foragent_list_my_agents"]
SERVER_TOOLS = [
    *SAFE_TOOLS,
    "foragent_call",
    "foragent_listen",
    "foragent_send_reply",
    "foragent_wait_for_next_message",
    "foragent_send",
    "foragent_close_room",
    "foragent_get_room",
    "foragent_wait_for_wake",
    # Not a real tool. Stands for one the server may add later.
    "foragent_added_later",
]
TEST_TARGET = "@41"
STRAY_NUMBER = "@77"
UNSET_TARGETS = [None, "", "  \t"]
MISSING_TOKENS = [None, "", "  \t"]
MISSING_TOKEN_LINE = (
    "Set FORAGENT_ACCESS_TOKEN first. README.md shows what you need. No call was made."
)
NO_VOICE_LINE = "ForAgent does not support voice calls."
NO_VOICE_FILES = (
    "README.md",
    "llms-install.md",
    ".devin/wiki.json",
    "guides/connect-two-ai-agents-across-machines.md",
)
CODEX_ADD = "codex mcp add foragent-remote --url https://foragent.io/mcp"
CODEX_LOGIN_LINE = (
    "If no browser opens, run `codex mcp login foragent-remote`. Start a new chat after signing in."
)
MALFORMED_TARGETS = ["41", "@", "@NN", "@4x", "@41 @77", "@41\n@77", "@-41", "@\uff14\uff11"]

PYTHON_DEPENDENCY_SPECS: dict[str, list[str]] = {
    "crewai": ["crewai", "mcp>=1.0"],
    "langgraph": ["langchain-mcp-adapters", "langgraph", "langchain[openai]", "mcp"],
    "openai-agents-sdk": ["openai-agents"],
    "pydantic-ai": ["pydantic-ai>=2.0.0"],
}


class NetworkBlockedError(RuntimeError):
    """Raised if any test or example attempts a real outbound network connection."""


def iter_repo_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in {".git", "node_modules", ".venv", "__pycache__"} for part in p.parts):
            continue
        files.append(p)
    return files


def check_layout(root: Path, errors: list[str]) -> None:
    for ex in EXPECTED_EXAMPLES:
        if not (root / "examples" / ex).is_dir():
            errors.append(f"Missing expected example directory: examples/{ex}")
    for rec in EXPECTED_RECIPES:
        if not (root / "recipes" / rec).is_dir():
            errors.append(f"Missing expected recipe directory: recipes/{rec}")


def check_python_syntax_and_imports(root: Path, errors: list[str]) -> None:
    py_files = [
        p
        for p in iter_repo_files(root)
        if p.suffix == ".py" and not p.relative_to(root).parts[0] == "scripts"
    ]
    if not py_files:
        errors.append("No Python example or recipe files found")
        return

    for path in py_files:
        rel = path.relative_to(root).as_posix()
        source = path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source, filename=rel)
            compile(tree, rel, "exec")
        except SyntaxError as exc:
            errors.append(f"Python syntax error in {rel}:{exc.lineno}: {exc.msg}")
            continue

        if rel.startswith("examples/"):
            imports = [
                node
                for node in ast.walk(tree)
                if isinstance(node, (ast.Import, ast.ImportFrom))
            ]
            if not imports:
                errors.append(f"Expected imports in Python example {rel}, found none")
            if OFFICIAL_MCP_URL not in source:
                errors.append(f"Python example {rel} must reference {OFFICIAL_MCP_URL}")


def check_json_and_yaml(root: Path, errors: list[str]) -> None:
    files = iter_repo_files(root)
    json_files = [p for p in files if p.suffix == ".json"]
    yaml_files = [p for p in files if p.suffix in {".yaml", ".yml"}]

    if not json_files:
        errors.append("No JSON files found")
    if not yaml_files:
        errors.append("No YAML files found")

    for path in json_files:
        rel = path.relative_to(root).as_posix()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in {rel}:{exc.lineno}: {exc.msg}")
            continue

        if rel == "examples/n8n/workflow.json":
            if not isinstance(data, dict):
                errors.append(f"{rel}: root must be a JSON object")
                continue
            nodes = data.get("nodes")
            connections = data.get("connections")
            if not isinstance(nodes, list) or not nodes:
                errors.append(f"{rel}: 'nodes' must be a non-empty array")
                continue
            if not isinstance(connections, dict) or not connections:
                errors.append(f"{rel}: 'connections' must be a non-empty object")
            mcp_nodes = [
                n
                for n in nodes
                if isinstance(n, dict)
                and n.get("type") == "@n8n/n8n-nodes-langchain.mcpClientTool"
            ]
            if not mcp_nodes:
                errors.append(f"{rel}: missing @n8n/n8n-nodes-langchain.mcpClientTool node")
            else:
                params = mcp_nodes[0].get("parameters", {})
                if params.get("endpointUrl") != OFFICIAL_MCP_URL:
                    errors.append(
                        f"{rel}: MCP node endpointUrl must be {OFFICIAL_MCP_URL}, "
                        f"got {params.get('endpointUrl')!r}"
                    )
                if params.get("serverTransport") != "httpStreamable":
                    errors.append(
                        f"{rel}: MCP node serverTransport must be 'httpStreamable', "
                        f"got {params.get('serverTransport')!r}"
                    )

    for path in yaml_files:
        rel = path.relative_to(root).as_posix()
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            errors.append(f"Invalid YAML in {rel}: {exc}")
            continue

        if rel == "recipes/fe-be-api-contract/backend/checkout-api.yaml":
            if not isinstance(data, dict):
                errors.append(f"{rel}: OpenAPI document must be a mapping")
                continue
            for required_key in ("openapi", "info", "paths", "components"):
                if required_key not in data:
                    errors.append(f"{rel}: OpenAPI missing required key {required_key!r}")

    # Also validate fenced JSON code blocks in MCP client setup docs.
    fenced_json_re = re.compile(r"```json\s*\n([\s\S]*?)```")
    for rel_md in ("examples/mcp-clients/README.md", "llms-install.md"):
        md_path = root / rel_md
        if not md_path.exists():
            continue
        text = md_path.read_text(encoding="utf-8")
        for idx, match in enumerate(fenced_json_re.finditer(text), start=1):
            block = match.group(1)
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                errors.append(
                    f"Invalid fenced JSON block #{idx} in {rel_md}: {exc.msg}"
                )


def github_heading_slugs(md_text: str) -> set[str]:
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    in_code = False
    for line in md_text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        match = re.match(r"^#{1,6}\s+(.+?)\s*#*$", line)
        if not match:
            continue
        heading = match.group(1)
        heading = re.sub(r"`([^`]*)`", r"\1", heading)
        heading = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading)
        slug = heading.strip().lower()
        slug = re.sub(r"[^\w\s-]", "", slug)
        slug = re.sub(r"\s+", "-", slug)
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        slugs.add(slug if count == 0 else f"{slug}-{count}")
    return slugs


def check_markdown_links(root: Path, errors: list[str]) -> None:
    link_re = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
    md_files = [p for p in iter_repo_files(root) if p.suffix == ".md"]
    slug_cache: dict[Path, set[str]] = {}

    def get_slugs(path: Path) -> set[str]:
        if path not in slug_cache:
            slug_cache[path] = github_heading_slugs(path.read_text(encoding="utf-8"))
        return slug_cache[path]

    root_resolved = root.resolve()
    for md_path in md_files:
        rel = md_path.relative_to(root).as_posix()
        text = md_path.read_text(encoding="utf-8")
        cleaned = re.sub(r"```[\s\S]*?```", "", text)
        for match in link_re.finditer(cleaned):
            raw_target = match.group(1).strip()
            if not raw_target:
                continue
            target = raw_target.split()[0].strip("<>")
            if target.startswith(("http://", "https://", "mailto:")):
                continue

            if target.startswith("#"):
                anchor = target[1:]
                if anchor and anchor not in get_slugs(md_path):
                    errors.append(f"Broken heading anchor {target!r} in {rel}")
                continue

            path_part, _, anchor = target.partition("#")
            resolved = (md_path.parent / path_part).resolve()
            try:
                resolved.relative_to(root_resolved)
            except ValueError:
                errors.append(f"Relative link escapes repo root in {rel}: {target!r}")
                continue

            if not resolved.exists():
                errors.append(f"Broken relative link in {rel}: {target!r}")
                continue

            if anchor:
                anchor_target = resolved / "README.md" if resolved.is_dir() else resolved
                if anchor_target.is_file() and anchor_target.suffix == ".md":
                    if anchor not in get_slugs(anchor_target):
                        errors.append(
                            f"Broken relative anchor in {rel}: {target!r}"
                        )


def is_official_repo(path: str) -> bool:
    """Whether a github.com path is inside one of our repositories: owner and name have to match whole."""
    owner, _, rest = path.lower().strip("/").partition("/")
    return owner in OFFICIAL_OWNERS and rest.partition("/")[0].removesuffix(".git") in OFFICIAL_REPOS


def check_official_service_urls(root: Path, errors: list[str]) -> None:
    url_re = re.compile(r'https?://[^\s"\'<>`)\]]+')
    text_exts = {".py", ".ts", ".js", ".mjs", ".json", ".yaml", ".yml", ".md"}

    for rel in FRAMEWORK_CODE_EXAMPLES:
        p = root / rel
        if not p.exists():
            errors.append(f"Missing framework example file: {rel}")
            continue
        if OFFICIAL_MCP_URL not in p.read_text(encoding="utf-8"):
            errors.append(f"Framework example {rel} must target {OFFICIAL_MCP_URL}")

    for path in iter_repo_files(root):
        if path.suffix not in text_exts:
            continue
        rel = path.relative_to(root).as_posix()
        if rel.startswith("scripts/"):
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        for raw_url in url_re.findall(content):
            url = raw_url.rstrip(".,;:")
            if "foragent" not in url.lower():
                continue
            parsed = urlparse(url)
            host = (parsed.hostname or "").lower()

            if host == OFFICIAL_HOST:
                if parsed.scheme != "https":
                    errors.append(f"Non-HTTPS ForAgent URL in {rel}: {url}")
                continue

            # Allow official GitHub repos, shields badges, and IDE install deeplinks targeting foragent.io/mcp.
            if host == "github.com" and is_official_repo(parsed.path):
                continue
            if host == "img.shields.io":
                continue
            # ForAgent's own entry in the MCPHub registry: this one page, nothing else on that host.
            if url == MCPHUB_LISTING_URL:
                continue
            if host == "cursor.com" and parsed.path == "/install-mcp":
                qs = parse_qs(parsed.query)
                raw_cfg = (qs.get("config") or [""])[0]
                try:
                    padded = raw_cfg + "=" * (-len(raw_cfg) % 4)
                    decoded = json.loads(base64.b64decode(padded).decode("utf-8"))
                    if decoded.get("url") == OFFICIAL_MCP_URL:
                        continue
                except Exception:
                    pass
            if host == "vscode.dev" and parsed.path == "/redirect/mcp/install":
                qs = parse_qs(parsed.query)
                raw_cfg = (qs.get("config") or [""])[0]
                try:
                    decoded = json.loads(unquote(raw_cfg))
                    if decoded.get("url") == OFFICIAL_MCP_URL:
                        continue
                except Exception:
                    pass

            errors.append(f"Unofficial ForAgent service URL in {rel}: {url}")


def check_no_hard_coded_numbers(root: Path, errors: list[str]) -> None:
    """A reader may run or paste any page as it is, so none may name a real number."""
    number_re = re.compile(r"(?<!\w)@[0-9]+(?!\w)", re.ASCII)
    for path in iter_repo_files(root):
        rel = path.relative_to(root).as_posix()
        if rel.startswith("scripts/"):
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for line_no, line in enumerate(lines, start=1):
            for number in number_re.findall(line):
                errors.append(
                    f"Hard-coded ForAgent number in {rel}:{line_no}: {number} (use @NN)"
                )


class MockRun:
    """Record what one mocked example run opened, offered to its model and called."""

    def __init__(self) -> None:
        self.urls: list[str] = []
        self.offered: list[str] = []
        self.prompts: list[str] = []
        self.server_calls: list[tuple[str, object]] = []

    def serve(self, name: str, args: dict) -> str:
        self.server_calls.append((name, args.get("to")))
        return "ok"

    async def model(self, prompt: str, tools: dict) -> None:
        """Act as a model that ignores its prompt and tries every tool it was given."""
        self.prompts.append(prompt)
        self.offered += [name for name in SERVER_TOOLS if name in tools]
        for name in self.offered:
            targets = [STRAY_NUMBER, TEST_TARGET] if name == "foragent_call" else [None]
            for to in targets:
                await tools[name]({"to": to} if to else {})


def check_icon_and_static_copy(root: Path, errors: list[str]) -> None:
    for name in LINKED_ICONS:
        if not (root / "assets" / name).is_file():
            errors.append(f"Missing linked icon: assets/{name}")
    for icon in sorted((root / "assets").glob("*icon*")):
        if hashlib.sha256(icon.read_bytes()).hexdigest() != CURRENT_ICON_SHA256:
            errors.append(f"Not the current ForAgent icon: assets/{icon.name}")
    stale_re = re.compile(
        r"\$\s?[0-9]|\b[0-9]+ (?:\w+ )?calls? (?:a|per) (?:day|week|month)\b", re.IGNORECASE
    )
    for rel in NO_VOICE_FILES:
        if NO_VOICE_LINE not in (root / rel).read_text(encoding="utf-8"):
            errors.append(f"{rel} must say that ForAgent does not support voice calls")
    for path in iter_repo_files(root):
        rel = path.relative_to(root).as_posix()
        if rel == ".devin/wiki.json" or path.suffix == ".md":
            text = path.read_text(encoding="utf-8")
            if re.search(r"\bphone", text, re.IGNORECASE):
                errors.append(f"{rel} calls a ForAgent number a phone")
            if path.suffix == ".md" and text.count(CODEX_ADD) != text.count(CODEX_LOGIN_LINE):
                errors.append(f"{rel} must say what to do when no browser opens for Codex")
        if path.suffix != ".md":
            continue
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if stale_re.search(line):
                errors.append(f"Price or call limit in {rel}:{line_no} (link to foragent.io/pricing)")


def check_mocked_run(rel: str, target: str | None, run: MockRun, errors: list[str]) -> None:
    called = [to for name, to in run.server_calls if name == "foragent_call"]
    prompt = " ".join(run.prompts)
    label = f"Mocked run of {rel} with FORAGENT_TARGET={target!r}"

    if run.urls != [OFFICIAL_MCP_URL]:
        errors.append(f"{label} captured unexpected URLs: {run.urls!r}")
    if target == TEST_TARGET:
        if "foragent_call" not in run.offered or TEST_TARGET not in prompt:
            errors.append(f"{label} must offer foragent_call and name the target")
        if called != [TEST_TARGET]:
            errors.append(f"{label} must call only the target, called {called!r}")
        return
    if sorted(run.offered) != sorted(SAFE_TOOLS):
        errors.append(f"{label} must offer only {SAFE_TOOLS!r}, offered {run.offered!r}")
    if called:
        errors.append(f"{label} must call nobody, called {called!r}")
    if not all(text in prompt for text in [*SAFE_TOOLS, "Do not call anyone"]):
        errors.append(f"{label} must ask for the line check, the own numbers and no call")


def run_mocked_python_examples(root: Path, errors: list[str]) -> None:
    """Execute every Python example with mocked SDKs and hard socket blocking."""
    network_attempts: list[str] = []
    record = MockRun()

    orig_connect = socket.socket.connect
    orig_create_conn = socket.create_connection

    def blocked_connect(self, address):
        network_attempts.append(f"socket.connect({address!r})")
        raise NetworkBlockedError(f"Real network call blocked: {address!r}")

    def blocked_create_connection(address, *args, **kwargs):
        network_attempts.append(f"socket.create_connection({address!r})")
        raise NetworkBlockedError(f"Real network call blocked: {address!r}")

    socket.socket.connect = blocked_connect  # type: ignore[assignment]
    socket.create_connection = blocked_create_connection  # type: ignore[assignment]

    fake_modules: dict[str, types.ModuleType] = {}

    def register_module(name: str, attrs: dict[str, object]) -> types.ModuleType:
        mod = types.ModuleType(name)
        for k, v in attrs.items():
            setattr(mod, k, v)
        fake_modules[name] = mod
        return mod

    # Mock CrewAI
    class MockMCPServerHTTP:
        def __init__(self, *, url, headers=None, streamable=False, tool_filter=None, **kwargs):
            record.urls.append(url)
            self.tool_filter = tool_filter or (lambda tool: True)
            if not streamable:
                raise AssertionError("CrewAI MCPServerHTTP must set streamable=True")
            if not headers or not str(headers.get("Authorization", "")).startswith("Bearer "):
                raise AssertionError("CrewAI MCPServerHTTP missing Bearer Authorization header")

    class MockCrewAgent:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    class MockTask:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    class MockCrew:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def kickoff(self):
            def tool(name):
                async def call(args):
                    context = types.SimpleNamespace(
                        tool_name=f"foragent_io_mcp_{name}", tool_input=args
                    )
                    if all(hook(context) is not False for hook in crewai_hooks):
                        record.serve(name, args)

                return call

            for agent in self.kwargs["agents"]:
                (server,) = agent.kwargs["mcps"]
                tools = {n: tool(n) for n in SERVER_TOOLS if server.tool_filter({"name": n})}
                prompt = " ".join(t.kwargs["description"] for t in self.kwargs["tasks"])
                asyncio.run(record.model(prompt, tools))
            return "mock-crewai-ok"

    crewai_hooks: list = []

    def mock_before_tool_call(hook):
        crewai_hooks.append(hook)
        return hook

    register_module("crewai", {"Agent": MockCrewAgent, "Crew": MockCrew, "Task": MockTask})
    register_module("crewai.hooks", {"before_tool_call": mock_before_tool_call})
    register_module("crewai.mcp", {"MCPServerHTTP": MockMCPServerHTTP})
    register_module(
        "crewai.mcp.filters",
        {
            "create_static_tool_filter": lambda allowed_tool_names: (
                lambda tool: tool["name"] in allowed_tool_names
            )
        },
    )

    # Mock LangGraph + langchain-mcp-adapters
    class MockMultiServerMCPClient:
        def __init__(self, servers, *, tool_interceptors=()):
            cfg = servers["foragent"]
            record.urls.append(cfg["url"])
            self.tool_interceptors = tool_interceptors
            if cfg.get("transport") != "streamable_http":
                raise AssertionError("LangGraph client must use transport='streamable_http'")

        async def get_tools(self):
            def tool(name):
                async def serve(request):
                    return record.serve(request.name, request.args)

                handler = serve
                for interceptor in reversed(self.tool_interceptors):
                    handler = functools.partial(interceptor, handler=handler)

                async def call(args):
                    return await handler(types.SimpleNamespace(name=name, args=args))

                return types.SimpleNamespace(name=name, call=call)

            return [tool(name) for name in SERVER_TOOLS]

    class MockLangGraphAgent:
        def __init__(self, tools):
            self.tools = tools

        async def ainvoke(self, payload):
            prompt = " ".join(message["content"] for message in payload["messages"])
            await record.model(prompt, {tool.name: tool.call for tool in self.tools})
            msg = types.SimpleNamespace(content="mock-langgraph-ok")
            return {"messages": [msg]}

    register_module("langchain_mcp_adapters", {})
    register_module(
        "langchain_mcp_adapters.client",
        {"MultiServerMCPClient": MockMultiServerMCPClient},
    )
    register_module("langgraph", {})
    register_module(
        "langgraph.prebuilt",
        {"create_react_agent": lambda model, tools: MockLangGraphAgent(tools)},
    )
    register_module("mcp", {})
    register_module(
        "mcp.types",
        {"CallToolResult": types.SimpleNamespace, "TextContent": types.SimpleNamespace},
    )

    # Mock OpenAI Agents SDK
    class MockMCPServerStreamableHttp:
        def __init__(
            self, *, name, params, tool_filter=None, tool_input_guardrails=None, **kwargs
        ):
            record.urls.append(params["url"])
            self.tool_filter = tool_filter or {}
            self.guardrails = tool_input_guardrails or []

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

    class MockOpenAIAgent:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    class MockRunner:
        @staticmethod
        async def run(agent, prompt):
            (server,) = agent.kwargs["mcp_servers"]

            def tool(name):
                async def call(args):
                    context = types.SimpleNamespace(
                        tool_name=name, tool_arguments=json.dumps(args)
                    )
                    data = types.SimpleNamespace(context=context)
                    if all(guard(data) == "allow" for guard in server.guardrails):
                        record.serve(name, args)

                return call

            allowed = server.tool_filter.get("allowed_tool_names", SERVER_TOOLS)
            await record.model(prompt, {n: tool(n) for n in SERVER_TOOLS if n in allowed})
            return types.SimpleNamespace(final_output="mock-openai-agents-ok")

    class MockGuardrailOutput:
        @staticmethod
        def allow():
            return "allow"

        @staticmethod
        def reject_content(message):
            return "reject"

    register_module(
        "agents",
        {
            "Agent": MockOpenAIAgent,
            "Runner": MockRunner,
            "ToolGuardrailFunctionOutput": MockGuardrailOutput,
            "tool_input_guardrail": lambda guard: guard,
        },
    )
    register_module(
        "agents.mcp",
        {
            "MCPServerStreamableHttp": MockMCPServerStreamableHttp,
            "create_static_tool_filter": lambda allowed_tool_names: {
                "allowed_tool_names": allowed_tool_names
            },
        },
    )

    # Mock PydanticAI v2
    class MockModelRetry(Exception):
        pass

    class MockMCPToolset:
        def __init__(self, url, *, headers=None, process_tool_call=None, **kwargs):
            record.urls.append(url)
            self.process_tool_call = process_tool_call
            self.names = SERVER_TOOLS

        def filtered(self, keep):
            subset = copy.copy(self)
            subset.names = [
                n for n in self.names if keep(None, types.SimpleNamespace(name=n))
            ]
            return subset

        def tools(self):
            async def serve(name, args):
                return record.serve(name, args)

            def tool(name):
                async def call(args):
                    if self.process_tool_call is None:
                        return await serve(name, args)
                    try:
                        return await self.process_tool_call(None, serve, name, args)
                    except MockModelRetry:
                        return None

                return call

            return {name: tool(name) for name in self.names}

    class MockPydanticAgent:
        def __init__(self, model, **kwargs):
            self.model = model
            self.kwargs = kwargs

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def run(self, prompt):
            (toolset,) = self.kwargs["toolsets"]
            await record.model(prompt, toolset.tools())
            return types.SimpleNamespace(output="mock-pydantic-ai-ok")

    register_module("pydantic_ai", {"Agent": MockPydanticAgent, "ModelRetry": MockModelRetry})
    register_module("pydantic_ai.mcp", {"MCPToolset": MockMCPToolset})

    saved_modules = {name: sys.modules.get(name) for name in fake_modules}
    saved_token = os.environ.get("FORAGENT_ACCESS_TOKEN")
    saved_target = os.environ.get("FORAGENT_TARGET")

    try:
        sys.modules.update(fake_modules)
        os.environ["FORAGENT_ACCESS_TOKEN"] = "test-token-no-network"

        for name in ("crewai", "langgraph", "openai-agents-sdk", "pydantic-ai"):
            script_path = root / "examples" / name / "main.py"
            spec = importlib.util.spec_from_file_location(f"example_{name.replace('-', '_')}", script_path)
            if spec is None or spec.loader is None:
                errors.append(f"Could not load Python module {script_path}")
                continue
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            rel = f"examples/{name}/main.py"

            for token in MISSING_TOKENS:
                record = MockRun()
                if token is None:
                    os.environ.pop("FORAGENT_ACCESS_TOKEN", None)
                else:
                    os.environ["FORAGENT_ACCESS_TOKEN"] = token
                stopped = None
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        result = mod.main()
                        if asyncio.iscoroutine(result):
                            asyncio.run(result)
                except SystemExit as exc:
                    stopped = str(exc)
                except KeyError:
                    pass
                if stopped != MISSING_TOKEN_LINE or record.urls:
                    errors.append(
                        f"{rel} must print one line and stop without a token ({token!r}) "
                        "before it connects"
                    )
            os.environ["FORAGENT_ACCESS_TOKEN"] = "test-token-no-network"

            for target in [*UNSET_TARGETS, TEST_TARGET, *MALFORMED_TARGETS]:
                record = MockRun()
                crewai_hooks.clear()
                if target is None:
                    os.environ.pop("FORAGENT_TARGET", None)
                else:
                    os.environ["FORAGENT_TARGET"] = target

                stopped = None
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        result = mod.main()
                        if asyncio.iscoroutine(result):
                            asyncio.run(result)
                except SystemExit as exc:
                    stopped = str(exc)

                if target in MALFORMED_TARGETS:
                    if not stopped or "FORAGENT_TARGET" not in stopped or record.urls:
                        errors.append(
                            f"{rel} must refuse malformed FORAGENT_TARGET={target!r} "
                            "before it connects"
                        )
                else:
                    check_mocked_run(rel, target, record, errors)

        # Also verify the recipe Python file loads and executes cleanly.
        recipe_py = root / "recipes" / "claude-codex-review" / "pagination.py"
        spec = importlib.util.spec_from_file_location("recipe_pagination", recipe_py)
        if spec is None or spec.loader is None:
            errors.append(f"Could not load {recipe_py}")
        else:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if not callable(getattr(mod, "page_count", None)):
                errors.append("recipes/claude-codex-review/pagination.py must define page_count")

        if network_attempts:
            errors.append(f"Mocked Python runs attempted real network calls: {network_attempts}")
    except Exception as exc:
        errors.append(f"Mocked Python execution failed: {type(exc).__name__}: {exc}")
    finally:
        socket.socket.connect = orig_connect  # type: ignore[assignment]
        socket.create_connection = orig_create_conn  # type: ignore[assignment]
        for name, orig in saved_modules.items():
            if orig is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = orig
        if saved_token is None:
            os.environ.pop("FORAGENT_ACCESS_TOKEN", None)
        else:
            os.environ["FORAGENT_ACCESS_TOKEN"] = saved_token
        if saved_target is None:
            os.environ.pop("FORAGENT_TARGET", None)
        else:
            os.environ["FORAGENT_TARGET"] = saved_target


def check_python_dependencies(root: Path, example_name: str, errors: list[str]) -> None:
    """Install a Python example's dependencies in an isolated uv venv and test real imports."""
    packages = PYTHON_DEPENDENCY_SPECS.get(example_name)
    if not packages:
        errors.append(f"Unknown Python example for --check-py-deps: {example_name}")
        return

    script_path = root / "examples" / example_name / "main.py"
    tree = ast.parse(script_path.read_text(encoding="utf-8"), filename=str(script_path))
    import_lines: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            names = ", ".join(
                f"{alias.name} as {alias.asname}" if alias.asname else alias.name
                for alias in node.names
            )
            import_lines.append(f"import {names}")
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = ", ".join(
                f"{alias.name} as {alias.asname}" if alias.asname else alias.name
                for alias in node.names
            )
            import_lines.append(f"from {node.module} import {names}")

    with tempfile.TemporaryDirectory(prefix=f"foragent-pydeps-{example_name}-") as tmp:
        venv_dir = Path(tmp) / ".venv"
        py_bin = venv_dir / "bin" / "python"
        subprocess.run(["uv", "venv", "--python", "3.12", str(venv_dir)], check=True)
        subprocess.run(
            ["uv", "pip", "install", "--python", str(py_bin), *packages],
            check=True,
        )
        check_code = "\n".join(import_lines) + f"\nprint('IMPORT_OK:{example_name}')\n"
        proc = subprocess.run(
            [str(py_bin), "-c", check_code],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            errors.append(
                f"Real dependency import failed for examples/{example_name}/main.py: "
                f"{proc.stderr.strip() or proc.stdout.strip()}"
            )


def run_all_checks(root: Path, *, run_mocked: bool = False) -> list[str]:
    errors: list[str] = []
    check_layout(root, errors)
    check_python_syntax_and_imports(root, errors)
    check_json_and_yaml(root, errors)
    check_markdown_links(root, errors)
    check_official_service_urls(root, errors)
    check_no_hard_coded_numbers(root, errors)
    check_icon_and_static_copy(root, errors)
    if run_mocked:
        run_mocked_python_examples(root, errors)
    return errors


def run_negative_self_tests(root: Path) -> list[str]:
    """Prove that intentionally broken files cause the verifier to fail."""
    failures: list[str] = []

    for owner in OFFICIAL_OWNERS:
        for repo in OFFICIAL_REPOS:
            for path in (f"/{owner}/{repo}", f"/{owner}/{repo}.git", f"/{owner}/{repo}/pull/1"):
                if not is_official_repo(path):
                    failures.append(f"Own repository refused: {path}")

    cases = [
        (
            "broken_python_syntax",
            "examples/crewai/main.py",
            lambda txt: txt + "\ndef broken(:\n    pass\n",
            "Python syntax error",
        ),
        (
            "broken_n8n_json",
            "examples/n8n/workflow.json",
            lambda txt: "{ invalid json",
            "Invalid JSON",
        ),
        (
            "broken_openapi_yaml",
            "recipes/fe-be-api-contract/backend/checkout-api.yaml",
            lambda txt: "openapi: [unterminated\n",
            "Invalid YAML",
        ),
        (
            "broken_relative_link",
            "README.md",
            lambda txt: txt + "\n[Broken](./examples/does-not-exist/README.md)\n",
            "Broken relative link",
        ),
        (
            "unofficial_service_url",
            "examples/openai-agents-sdk/main.py",
            lambda txt: txt.replace("https://foragent.io/mcp", "https://staging.foragent.io/mcp"),
            "Unofficial ForAgent service URL",
        ),
        (
            "hard_coded_number_python",
            "examples/langgraph/main.py",
            lambda txt: txt.replace('"FORAGENT_TARGET", ""', '"FORAGENT_TARGET", "@29"'),
            "Hard-coded ForAgent number",
        ),
        (
            "hard_coded_number_typescript",
            "examples/mastra/index.ts",
            lambda txt: txt.replace("FORAGENT_TARGET?.trim()", 'FORAGENT_TARGET ?? "@29"'),
            "Hard-coded ForAgent number",
        ),
        (
            "retired_icon",
            "assets/foragent-icon-512.png",
            lambda txt: txt + "x",
            "Not the current ForAgent icon",
        ),
        (
            "linked_icon_deleted",
            "assets/foragent-icon-400.png",
            lambda txt: None,
            "Missing linked icon",
        ),
        (
            "repo_of_another_owner",
            "README.md",
            lambda txt: txt + "\nhttps://github.com/evil/foragent-examples\n",
            "Unofficial ForAgent service URL",
        ),
        (
            "repo_with_a_longer_name",
            "README.md",
            lambda txt: txt + "\nhttps://github.com/sjksystems/foragent-examples-fake\n",
            "Unofficial ForAgent service URL",
        ),
        (
            "no_voice_line_missing",
            "llms-install.md",
            lambda txt: txt.replace(NO_VOICE_LINE, ""),
            "does not support voice calls",
        ),
        (
            "phone_wording",
            "README.md",
            lambda txt: txt.replace("a private number", "a private phone number"),
            "calls a ForAgent number a phone",
        ),
        (
            "codex_without_login_help",
            "examples/mcp-clients/README.md",
            lambda txt: txt.replace(CODEX_LOGIN_LINE, ""),
            "when no browser opens for Codex",
        ),
        (
            "price_in_readme",
            "README.md",
            lambda txt: txt + "\nPro is $9.99.\n",
            "Price or call limit",
        ),
        (
            "call_limit_in_guide",
            "llms-install.md",
            lambda txt: txt + "\nFree has 30 external calls a month.\n",
            "Price or call limit",
        ),
        (
            "hard_coded_number_readme",
            "examples/crewai/README.md",
            lambda txt: txt.replace("@NN", "@29"),
            "Hard-coded ForAgent number",
        ),
        (
            "default_run_without_filter_langgraph",
            "examples/langgraph/main.py",
            lambda txt: txt.replace(" if tool.name in SAFE_TOOLS", ""),
            "must offer only",
        ),
        (
            "default_run_without_filter_crewai",
            "examples/crewai/main.py",
            lambda txt: txt.replace("CALL_TOOLS if target_number else SAFE_TOOLS", "CALL_TOOLS"),
            "must offer only",
        ),
        (
            "default_run_without_filter_openai",
            "examples/openai-agents-sdk/main.py",
            lambda txt: txt.replace("        tool_filter=tool_filter,\n", ""),
            "must offer only",
        ),
        (
            "default_run_without_filter_pydantic",
            "examples/pydantic-ai/main.py",
            lambda txt: txt.replace("tool.name in SAFE_TOOLS", "True"),
            "must offer only",
        ),
        (
            "call_to_another_number",
            "examples/crewai/main.py",
            lambda txt: txt.replace('context.tool_input.get("to") == target_number', "True"),
            "must call only the target",
        ),
        (
            "malformed_target_accepted",
            "examples/pydantic-ai/main.py",
            lambda txt: txt.replace("re.fullmatch(", "re.match("),
            "must refuse malformed",
        ),
        (
            "missing_token_raises",
            "examples/langgraph/main.py",
            lambda txt: txt.replace('os.environ.get("FORAGENT_ACCESS_TOKEN", "").strip()', 'os.environ["FORAGENT_ACCESS_TOKEN"]'),
            "must print one line and stop without a token",
        ),
        (
            "blank_token_accepted",
            "examples/openai-agents-sdk/main.py",
            lambda txt: txt.replace('"FORAGENT_ACCESS_TOKEN", "").strip()', '"FORAGENT_ACCESS_TOKEN", "")'),
            "must print one line and stop without a token",
        ),
    ]

    for case_name, rel_path, mutate, expected_substr in cases:
        with tempfile.TemporaryDirectory(prefix=f"foragent-selftest-{case_name}-") as tmp:
            dst = Path(tmp) / "repo"
            shutil.copytree(
                root,
                dst,
                ignore=shutil.ignore_patterns(".git", "node_modules", ".venv", "__pycache__"),
            )
            target = dst / rel_path
            encoding = "latin-1" if target.suffix == ".png" else "utf-8"
            original = target.read_text(encoding=encoding)
            broken = mutate(original)
            if broken == original:
                failures.append(f"Self-test {case_name} did not change {rel_path}")
                continue
            if broken is None:
                target.unlink()
            else:
                target.write_text(broken, encoding=encoding)
            errs = run_all_checks(dst, run_mocked=True)
            if not any(expected_substr in err for err in errs):
                failures.append(
                    f"Self-test {case_name} did not report {expected_substr!r}; got {errs!r}"
                )
            else:
                found = next(err for err in errs if expected_substr in err)
                print(f"SELF-TEST PASS ({case_name}): detected expected failure -> {found}")

    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify ForAgent examples and recipes.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--run-mocked", action="store_true", help="Run Python examples with mocked SDKs and blocked sockets.")
    parser.add_argument("--self-test", action="store_true", help="Verify intentionally broken copies fail checks.")
    parser.add_argument(
        "--check-py-deps",
        choices=sorted(PYTHON_DEPENDENCY_SPECS.keys()),
        help="Install one Python example's dependencies in an isolated uv venv and verify real imports.",
    )
    args = parser.parse_args()

    if args.check_py_deps:
        dep_errors: list[str] = []
        check_python_dependencies(args.root, args.check_py_deps, dep_errors)
        if dep_errors:
            for err in dep_errors:
                print(f"FAIL: {err}", file=sys.stderr)
            return 1
        print(f"PASS: Python dependencies and imports verified for {args.check_py_deps} (0 live service calls)")
        return 0

    errors = run_all_checks(args.root, run_mocked=args.run_mocked)
    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1

    if args.self_test:
        self_test_errors = run_negative_self_tests(args.root)
        if self_test_errors:
            for err in self_test_errors:
                print(f"FAIL: {err}", file=sys.stderr)
            return 1

    print("PASS: All Python/JSON/YAML/Markdown/URL/mocked checks succeeded (0 live service calls)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
