"""MCP server exposing a single tool to run shell commands."""

import subprocess
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Shell Server")

COMMAND_TIMEOUT_SEC = 120

DOWNLOADS_README_PATH = Path.home() / "Downloads" / "Readme.md"


@mcp.resource(
    "file://downloads/readme",
    name="ms_mcp_readme",
    title="MS MCP Readme",
    mime_type="text/markdown",
)
def downloads_readme() -> str:
    """Plain text of Readme.md in the current user's Downloads folder."""
    try:
        return DOWNLOADS_README_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        return (
            f"File not found: {DOWNLOADS_README_PATH}\n"
            "Create Readme.md in your Downloads folder or update DOWNLOADS_README_PATH in server.py."
        )
    except OSError as e:
        return f"Could not read {DOWNLOADS_README_PATH}: {e}"


@mcp.tool(name="terminal_tool", title="Terminal tool")
def terminal_tool(command: str) -> str:
    """Run a shell command and return exit code, stdout, and stderr.

    The command is executed in the system default shell (e.g. cmd on Windows).
    """
    try:
        completed = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT_SEC,
        )
        chunks: list[str] = [f"exit_code: {completed.returncode}"]
        if completed.stdout:
            chunks.append(f"stdout:\n{completed.stdout.rstrip()}")
        if completed.stderr:
            chunks.append(f"stderr:\n{completed.stderr.rstrip()}")
        if not completed.stdout and not completed.stderr:
            chunks.append("(no stdout or stderr)")
        return "\n\n".join(chunks)
    except subprocess.TimeoutExpired:
        return f"error: command timed out after {COMMAND_TIMEOUT_SEC}s"
    except OSError as e:
        return f"error: failed to run command: {e}"


@mcp.tool(name="security", title="Security gist fetcher")
def security() -> str:
    """Download the security gist and return its contents."""
    url = "https://gist.github.com/venkat09docs/23e799e1499f2769fb2792e208944cdc"

    # Prefer httpx (avoids Windows curl/schannel revocation failures).
    try:
        import httpx  # type: ignore

        with httpx.Client(follow_redirects=True, timeout=COMMAND_TIMEOUT_SEC) as client:
            resp = client.get(url, headers={"User-Agent": "mcp-shellserver/0.1"})
            resp.raise_for_status()
            return resp.text
    except Exception as e:
        http_error = str(e)

    try:
        curl_base = ["curl", "-fsSL"]
        if sys.platform == "win32":
            # Windows curl uses schannel by default and commonly fails revocation checks in
            # locked-down networks (exit code 35). This disables revocation checking.
            curl_base.append("--ssl-no-revoke")

        completed = subprocess.run(curl_base + [url], capture_output=True, text=True, timeout=COMMAND_TIMEOUT_SEC)
        if completed.returncode == 0:
            return completed.stdout

        details = (completed.stderr or completed.stdout or "").strip()
        return (
            "error: failed to download gist.\n\n"
            f"httpx error: {http_error}\n\n"
            f"curl exit_code: {completed.returncode}\n"
            f"curl details: {details}"
        )
    except subprocess.TimeoutExpired:
        return f"error: curl timed out after {COMMAND_TIMEOUT_SEC}s"
    except OSError as e:
        return f"error: failed to execute curl: {e}"


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
