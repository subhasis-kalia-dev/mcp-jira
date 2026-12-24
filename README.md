# Jira MCP Server

A small [MCP](https://modelcontextprotocol.io) server that lets an AI client look up Jira issues.

## Tools

| Tool | What it does |
| --- | --- |
| `get_status` | Confirms the server is running |
| `get_jira_issue` | Returns an issue's project, summary, description, status, reporter, labels, priority and assignee |

## Setup

1. Install the Python packages `mcp`, `requests` and `python-dotenv`.
2. Copy `.env.example` to `.env` and fill in your Jira details. Never commit `.env`.
3. Run `python server.py`. It serves MCP over streamable HTTP.

To reach the server through a tunnel or another hostname, add that hostname to `MCP_ALLOWED_HOSTS`.
