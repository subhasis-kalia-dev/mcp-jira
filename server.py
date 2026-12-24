import hmac
import os
import re

import requests
import uvicorn
from dotenv import load_dotenv
from mcp.server import MCPServer

from mcp.server.transport_security import TransportSecuritySettings

# Load variables from .env
load_dotenv()

# Create MCP server
mcp = MCPServer("Jira MCP Server")

# Jira configuration
JIRA_BASE_URL = os.getenv("JIRA_BASE_URL")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")

# Clients must send this value as "Authorization: Bearer <token>"
MCP_AUTH_TOKEN = os.getenv("MCP_AUTH_TOKEN", "")
MIN_TOKEN_LENGTH = 32

ISSUE_KEY = re.compile(r"[A-Za-z][A-Za-z0-9_]*-[0-9]+")


class BearerAuth:
    """Reject any HTTP request that does not carry the shared access token."""

    def __init__(self, app, token: str):
        if len(token) < MIN_TOKEN_LENGTH:
            raise ValueError(f"MCP_AUTH_TOKEN must be at least {MIN_TOKEN_LENGTH} characters")
        self.app = app
        self.expected = f"Bearer {token}".encode()

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            supplied = dict(scope["headers"]).get(b"authorization", b"")
            if not hmac.compare_digest(supplied, self.expected):
                await send({
                    "type": "http.response.start",
                    "status": 401,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"www-authenticate", b"Bearer"),
                    ],
                })
                await send({"type": "http.response.body", "body": b'{"error":"unauthorized"}'})
                return
        await self.app(scope, receive, send)


@mcp.tool()
def get_status() -> str:
    """Return the status of the MCP server."""
    return "Jira MCP Server is working!"


@mcp.tool()
def get_jira_issue(issue_key: str) -> str:
    """Get detailed information about a Jira issue."""

    # Only a real issue key may go into the URL, so it cannot reach other Jira endpoints
    if not ISSUE_KEY.fullmatch(issue_key):
        return "Invalid issue key. Expected a format like PROJ-123."

    url = f"{JIRA_BASE_URL}/rest/api/3/issue/{issue_key}"

    try:
        response = requests.get(
            url,
            auth=(JIRA_EMAIL, JIRA_API_TOKEN),
            headers={
                "Accept": "application/json"
            },
            timeout=15,
        )
    except requests.exceptions.RequestException:
        return "Jira request failed: could not reach Jira."

    if response.status_code != 200:
        return f"Jira request failed: {response.status_code}"

    issue = response.json()
    fields = issue["fields"]

    # -----------------------------
    # Basic issue information
    # -----------------------------
    key = issue.get("key", "")
    summary = fields.get("summary", "")

    # -----------------------------
    # Project information
    # -----------------------------
    project = fields.get("project") or {}

    project_id = project.get("id", "")
    project_key = project.get("key", "")
    project_name = project.get("name", "")

    # -----------------------------
    # Status
    # -----------------------------
    status = fields.get("status") or {}
    status_name = status.get("name", "")

    # -----------------------------
    # Reporter
    # -----------------------------
    reporter = fields.get("reporter") or {}
    reporter_name = reporter.get("displayName", "Unknown")

    # -----------------------------
    # Labels
    # -----------------------------
    labels = fields.get("labels") or []

    if labels:
        labels_text = ", ".join(labels)
    else:
        labels_text = "None"

    # -----------------------------
    # Description
    # Jira returns description
    # in Atlassian Document Format
    # -----------------------------
    description_data = fields.get("description")

    if description_data:
        description_parts = []

        for block in description_data.get("content", []):
            for content in block.get("content", []):
                if content.get("type") == "text":
                    description_parts.append(
                        content.get("text", "")
                    )

        description = " ".join(description_parts)

        if not description:
            description = "None"

    else:
        description = "None"



        # -----------------------------
    # Priority
    # -----------------------------
    priority = fields.get("priority") or {}
    priority_name = priority.get("name", "None")

    # -----------------------------
    # Assignee
    # -----------------------------
    assignee = fields.get("assignee") or {}
    assignee_name = assignee.get("displayName", "Unassigned")

    # -----------------------------
    # Return MCP tool response
    # -----------------------------
    return (
        f"Issue Key: {key}\n"
        f"Project ID: {project_id}\n"
        f"Project Key: {project_key}\n"
        f"Project Name: {project_name}\n"
        f"\n"
        f"Summary: {summary}\n"
        f"Description: {description}\n"
        f"Status: {status_name}\n"
        f"Reporter: {reporter_name}\n"
        f"Labels: {labels_text}\n"
        f"Priority: {priority_name}\n"
        f"Assignee: {assignee_name}\n"
    )


def build_app():
    """Build the MCP web app with host checks and token authentication."""
    security = TransportSecuritySettings(
        allowed_hosts=[
            "127.0.0.1:8000",
            "localhost:8000",
            # Extra public hosts (e.g. a tunnel), comma-separated
            *[h.strip() for h in os.getenv("MCP_ALLOWED_HOSTS", "").split(",") if h.strip()],
        ]
    )
    return BearerAuth(mcp.streamable_http_app(transport_security=security), MCP_AUTH_TOKEN)


if __name__ == "__main__":
    try:
        app = build_app()
    except ValueError as error:
        raise SystemExit(f"{error}. See README.md.")
    uvicorn.run(app, host="127.0.0.1", port=8000)
