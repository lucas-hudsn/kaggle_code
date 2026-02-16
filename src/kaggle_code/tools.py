"""Tool integrations for Kaggle Code Agent."""

import asyncio
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Optional

import httpx


class ToolResult:
    def __init__(self, success: bool, output: str = "", error: str = ""):
        self.success = success
        self.output = output
        self.error = error

    @property
    def content(self) -> str:
        return self.output or self.error

    def __str__(self) -> str:
        return self.content


class ToolRegistry:
    def __init__(self):
        self.tools: dict[str, Callable] = {}
        self._register_default_tools()

    def _register_default_tools(self):
        self.register("bash", self.bash)
        self.register("python", self.run_python)
        self.register("kaggle", self.kaggle)
        self.register("jupyter", self.jupyter)
        self.register("webfetch", self.webfetch)
        self.register("codesearch", self.codesearch)
        self.register("websearch", self.websearch)

    def register(self, name: str, func: Callable):
        self.tools[name] = func

    def get(self, name: str) -> Optional[Callable]:
        return self.tools.get(name)

    def list_tools(self) -> list[str]:
        return list(self.tools.keys())

    def bash(self, command: str, cwd: Optional[Path] = None) -> ToolResult:
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=cwd or Path.cwd(),
                capture_output=True,
                text=True,
                timeout=300,
            )
            success = result.returncode == 0
            output = result.stdout if success else ""
            error = result.stderr if not success else ""
            return ToolResult(success, output, error)
        except subprocess.TimeoutExpired:
            return ToolResult(False, "", "Command timed out after 300 seconds")
        except Exception as e:
            return ToolResult(False, "", str(e))

    def run_python(self, code: str, cwd: Optional[Path] = None) -> ToolResult:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            temp_file = f.name
        try:
            result = subprocess.run(
                ["python", temp_file],
                cwd=cwd or Path.cwd(),
                capture_output=True,
                text=True,
                timeout=300,
            )
            success = result.returncode == 0
            output = result.stdout if success else ""
            error = result.stderr if not success else ""
            return ToolResult(success, output, error)
        except subprocess.TimeoutExpired:
            return ToolResult(False, "", "Python execution timed out after 300 seconds")
        except Exception as e:
            return ToolResult(False, "", str(e))
        finally:
            Path(temp_file).unlink(missing_ok=True)

    def kaggle(self, args: str, cwd: Optional[Path] = None) -> ToolResult:
        return self.bash(f"kaggle {args}", cwd)

    def jupyter(
        self,
        operation: str,
        notebook: str = "notebook.ipynb",
        code: str = "",
        cwd: Optional[Path] = None,
    ) -> ToolResult:
        if operation == "create":
            nb = {
                "cells": [],
                "metadata": {"kernelspec": {"name": "python3"}},
                "nbformat": 4,
                "nbformat_minor": 4,
            }
            notebook_path = Path(cwd or Path.cwd()) / notebook
            with open(notebook_path, "w") as f:
                json.dump(nb, f)
            return ToolResult(True, f"Created {notebook}")
        elif operation == "run":
            return self.bash(f"jupyter nbconvert --to notebook --execute {notebook}", cwd)
        elif operation == "add_cell":
            notebook_path = Path(cwd or Path.cwd()) / notebook
            if notebook_path.exists():
                with open(notebook_path) as f:
                    nb = json.load(f)
                nb["cells"].append({"cell_type": "code", "source": code, "outputs": []})
                with open(notebook_path, "w") as f:
                    json.dump(nb, f)
                return ToolResult(True, f"Added cell to {notebook}")
            return ToolResult(False, "", f"Notebook {notebook} not found")
        return ToolResult(False, "", f"Unknown operation: {operation}")

    def webfetch(self, url: str, format: str = "markdown") -> ToolResult:
        try:
            headers = {"User-Agent": "Mozilla/5.0 (compatible; KaggleCodeAgent/1.0)"}
            response = httpx.get(url, headers=headers, timeout=30)
            if response.status_code == 200:
                content = response.text
                if len(content) > 10000:
                    content = content[:10000] + "\n... [truncated]"
                return ToolResult(True, content)
            return ToolResult(False, "", f"HTTP {response.status_code}")
        except Exception as e:
            return ToolResult(False, "", str(e))

    def codesearch(self, query: str, tokens: int = 5000) -> ToolResult:
        try:
            from exa_py import Exa

            exa = Exa(os.getenv("EXA_API_KEY"))
            results = exa.search(
                query,
                num_results=10,
                type="code",
                language="python",
            )
            output = []
            for r in results.results:
                output.append(f"## {r.title}\n{r.url}\n{r.text[:500]}\n")
            return ToolResult(True, "\n".join(output))
        except ImportError:
            return ToolResult(False, "", "exa-py not installed. Run: pip install exa-py")
        except Exception as e:
            return ToolResult(False, "", str(e))

    def websearch(self, query: str, num_results: int = 8) -> ToolResult:
        try:
            from exa_py import Exa

            exa = Exa(os.getenv("EXA_API_KEY"))
            results = exa.search(query, num_results=num_results)
            output = []
            for r in results.results:
                output.append(f"### {r.title}\n{r.url}\n{r.snippet}\n")
            return ToolResult(True, "\n".join(output))
        except ImportError:
            return ToolResult(False, "", "exa-py not installed. Run: pip install exa-py")
        except Exception as e:
            return ToolResult(False, "", str(e))

    def execute(self, tool_name: str, args: str, cwd: Optional[Path] = None) -> ToolResult:
        tool = self.get(tool_name)
        if not tool:
            return ToolResult(False, "", f"Unknown tool: {tool_name}")
        try:
            return tool(args, cwd)
        except TypeError:
            try:
                return tool(args)
            except Exception as e:
                return ToolResult(False, "", str(e))


def scrape_competition_details(competition: str) -> dict:
    url = f"https://www.kaggle.com/competitions/{competition}"
    tool = ToolRegistry()
    result = tool.webfetch(url)
    if not result.success:
        return {"error": result.error}

    details = {"url": url}
    content = result.output.lower()

    if "kaggle" in content:
        details["source"] = "Kaggle"
    if "deadline" in content or "ends" in content:
        details["status"] = "Active"
    if "evaluate" in content:
        eval_idx = content.find("evaluate")
        details["evaluation"] = result.output[max(0, eval_idx - 50) : eval_idx + 200]

    return details


def search_huggingface(query: str, task: str = "text-generation") -> list[dict]:
    url = f"https://huggingface.co/api/models?search={query}&sort=downloads&direction=-1&limit=10"
    tool = ToolRegistry()
    result = tool.webfetch(url)
    if not result.success:
        return [{"error": result.error}]

    try:
        models = json.loads(result.output)
        return [
            {
                "name": m.get("modelId", ""),
                "downloads": m.get("downloads", 0),
                "task": task,
                "url": f"https://huggingface.co/{m.get('modelId', '')}",
            }
            for m in models
        ]
    except json.JSONDecodeError:
        return [{"error": "Failed to parse HuggingFace response"}]


tool_registry = ToolRegistry()
