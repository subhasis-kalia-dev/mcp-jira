# Jira MCP Server

A small [MCP](https://modelcontextprotocol.io) server that lets an AI client look up Jira issues. It only reads; it can't change anything in Jira.

## Tools

| Tool | What it does |
| --- | --- |
| `get_status` | Confirms the server is running |
| `get_jira_issue` | Returns an issue's project, summary, description, status, reporter, labels, priority and assignee |

## Run

```bash
pip install -r requirements.txt
cp .env.example .env             # then fill it in
python server.py
```

The server listens on `http://127.0.0.1:8000/mcp`.

## Settings

Put these in `.env`. Never commit that file.

| Variable | Purpose |
| --- | --- |
| `JIRA_BASE_URL` | Your Jira site, such as `https://your-site.atlassian.net` |
| `JIRA_EMAIL` | The Jira account's email |
| `JIRA_API_TOKEN` | That account's API token |
| `MCP_AUTH_TOKEN` | Required. The access token that clients must send, at least 32 characters |
| `MCP_ALLOWED_HOSTS` | Optional. Extra host names, separated by commas |

Generate an access token with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Connect a client

Send the access token with every request:

```json
{
  "mcpServers": {
    "jira": {
      "type": "http",
      "url": "http://127.0.0.1:8000/mcp",
      "headers": { "Authorization": "Bearer YOUR_MCP_AUTH_TOKEN" }
    }
  }
}
```

Setting names vary between clients.

## Security

- Anyone with the access token can read every issue that the Jira account can see. Use an account with as little access as possible.
- If you use a tunnel, use HTTPS and add its host name to `MCP_ALLOWED_HOSTS`.

## Tests

```bash
pip install pytest httpx
pytest
```
