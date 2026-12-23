# ServiceNow tools for Open WebUI (demo)

Runs the open source `servicenow-mcp` server with **get, list and update tools only** and publishes it over HTTPS so that Open WebUI can connect to it. Create, delete, approve, publish and commit tools are refused by the server.

For a demo with a ServiceNow developer instance. Do not point it at client or production data.

## Before you start

- A ServiceNow developer instance, awake (open it in a browser first)
- A user on that instance for this demo, with the roles it needs to read and update the records you will show

## Option A: host on Render (free)

1. In Render, choose New > Web Service and connect this repository.
2. Pick Docker as the runtime and the Free plan.
3. Add the four variables from `.env.example` as environment variables.
4. Set the health check path to `/health` and deploy.
5. Open `https://<your-app>.onrender.com/health`. It should show `"status":"ok"` and `"tools":45`.
6. Go to "Connect Open WebUI" below and use `https://<your-app>.onrender.com` as the address.

The free plan sleeps after 15 idle minutes and takes about a minute to wake. Open the `/health` link a few minutes before the demo.

## Option B: run on a laptop with a tunnel

Needs Docker Desktop, running.

### Configure

Copy `.env.example` to `.env` and fill it in. To generate the token in PowerShell:

    -join ((48..57)+(65..90)+(97..122) | Get-Random -Count 40 | % {[char]$_})

Put values in as they are, without quotes. If the password contains `$` or `#`, wrap it in single quotes.

### Start

    docker compose up -d --build
    docker compose logs tunnel

Copy the `https://....trycloudflare.com` address from the log. Open `<address>/health` in a browser. It should show `"status":"ok"` and `"tools":45`.

## Connect Open WebUI

Admin Settings > Integrations > External Tool Servers > **+**

| Field | Value |
|---|---|
| Type | MCP Streamable HTTP |
| Name / ID | ServiceNow / `servicenow` |
| URL | `<address>/mcp` |
| Auth | Bearer, with the `MCP_BEARER_TOKEN` value |
| Access | Only the people running the demo |

Use the refresh icon beside the URL to verify, then Save. In a new chat, turn the ServiceNow tool on from the tools button.

## Try it

- List the 5 most recent incidents
- Show me the details of INC0010001
- Add a work note to INC0010001 saying the user confirmed the fix
- List change requests

## Good to know

- Laptop option only: the address changes whenever the tunnel container restarts. Update the URL in Open WebUI when it does. Keep the computer awake during the demo.
- Story, epic, scrum task and project tools need the matching ServiceNow plugins on the instance.
- Every action appears in ServiceNow as the one configured user.
- To show fewer tools, delete lines from `tool_packages.yaml` and redeploy. Fewer tools usually means the model picks the right one more often.

## Troubleshooting

| Symptom | Check |
|---|---|
| `Missing settings` in the logs | A variable is not set |
| 401 when verifying | The token in Open WebUI does not match `MCP_BEARER_TOKEN` |
| Tools list, but every call fails | Instance asleep, or wrong instance URL, user or password |
| 403 from ServiceNow | The user lacks the role for that table |

## Stop the laptop option

    docker compose down

Then remove the connection from Open WebUI.
