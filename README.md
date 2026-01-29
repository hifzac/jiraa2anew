# Jira A2A Agent

An intelligent Jira assistant powered by Google Gemini AI, compliant with the A2A (Agent-to-Agent) protocol for seamless integration with ServiceNow AI Agent Studio.

## Features

- 🤖 **AI-Powered Natural Language Processing** - Understands queries in plain English
- 🔄 **Complete Jira Operations** - Projects, issues, workflows, comments, assignments
- 🔍 **JQL Support** - Construct and execute complex Jira Query Language searches
- 📊 **A2A Protocol Compliant** - Works with ServiceNow and other A2A platforms
- ⚡ **Async Architecture** - High-performance async/await implementation
- 🎯 **Production Ready** - Error handling, logging, type hints

## Architecture

```
┌─────────────────┐
│   A2A Client    │ (ServiceNow AI Agent Studio)
│  (Now Assist)   │
└────────┬────────┘
         │ A2A Protocol
         ▼
┌─────────────────┐
│  A2A Server     │ (server.py)
│  Agent Card     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ JiraA2AExecutor │ (jira_a2a_executor.py)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Jira AI Agent   │ (jira_intelligent_agent.py)
│ Google Gemini   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Jira API Client │ (jira_api_client.py)
│  REST API v3    │
└─────────────────┘
```

## Prerequisites

- Python 3.9 or higher
- Jira Cloud account with API access
- Google Gemini API key
- ServiceNow AI Agent Studio (for production integration)

## Installation

### 1. Clone and Setup

```bash
# Create project directory
mkdir jira-a2a-agent
cd jira-a2a-agent

# Copy all files to this directory

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your credentials
nano .env  # or use your preferred editor
```

Required environment variables:

```bash
# Jira Configuration
JIRA_DOMAIN=https://your-company.atlassian.net
JIRA_USER_EMAIL=your-email@company.com
JIRA_TOKEN=your_jira_api_token

# Google Gemini Configuration
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.0-flash-exp

# Server Configuration (defaults shown)
SERVER_HOST=0.0.0.0
SERVER_PORT=8080
PUBLIC_URL=http://localhost:8080
```

### 3. Get Your API Credentials

#### Jira API Token

1. Go to https://id.atlassian.com/manage-profile/security/api-tokens
2. Click "Create API token"
3. Give it a name (e.g., "A2A Agent")
4. Copy the token and add to `.env` as `JIRA_TOKEN`

#### Google Gemini API Key

1. Go to https://aistudio.google.com/app/apikey
2. Create a new API key
3. Copy and add to `.env` as `GEMINI_API_KEY`

## Usage

### Local Testing

#### Start the Server

```bash
python server.py
```

You should see:

```
============================================================
Starting Jira A2A Agent Server
============================================================
Host: 0.0.0.0
Port: 8080
Agent Card: http://localhost:8080/.well-known/agent.json
Health Check: http://localhost:8080/health
============================================================
```

#### Test with Client

In another terminal:

```bash
# Activate virtual environment
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Run interactive client
python client.py
```

Example interaction:

```
You: List all my projects
🤖 Agent: 📁 Found 3 project(s):

• DEMO - Demo Project
• TEST - Test Project
• PROD - Production Project

You: Show me high priority bugs in DEMO
🤖 Agent: 🔍 Found 5 issue(s):

• DEMO-123 [Bug] - Login validation fails
  Status: Open | Priority: High | Assignee: john.doe

• DEMO-124 [Bug] - API timeout on large requests
  Status: In Progress | Priority: High | Assignee: jane.smith
...
```

#### Single Message Test

```bash
# Send one message and exit
python client.py -m "List all projects"

# Check agent card
python client.py --card

# Health check
python client.py --health
```

### Integration with ServiceNow

1. **Deploy your agent** to a publicly accessible URL (Render, Heroku, AWS, etc.)

2. **Update PUBLIC_URL** in `.env`:
   ```bash
   PUBLIC_URL=https://your-agent.yourcompany.com
   ```

3. **In ServiceNow AI Agent Studio**:
   - Navigate to AI Agent Studio
   - Click "Add Agent"
   - Enter your agent URL: `https://your-agent.yourcompany.com`
   - The system will fetch `/.well-known/agent.json`
   - Configure and activate the agent

4. **Test in Now Assist**:
   ```
   User: @jira-agent list all my projects
   Agent: [Lists projects from your Jira instance]
   ```

## Supported Commands

### Project Management

- "List all projects"
- "Show me available projects"
- "What projects do I have access to?"

### Issue Search

- "Find bugs in project DEMO"
- "Show issues assigned to me"
- "Search for high priority tasks"
- "List open issues created this week"

### Issue Details

- "Get details for DEMO-123"
- "Show me issue TEST-456"
- "What's the status of PROJ-789?"

### Creating Issues

- "Create a bug in DEMO: Login button not working"
- "Create task: Write API documentation"
- "New issue: Implement user authentication"

### Updating Issues

- "Update DEMO-123 summary to 'Fix validation error'"
- "Change TEST-456 priority to High"
- "Modify description of PROJ-789"

### Comments

- "Add comment to DEMO-123: Fixed in latest release"
- "Comment on TEST-456: Needs more testing"

### Workflow Transitions

- "Move DEMO-123 to In Progress"
- "Mark TEST-456 as Done"
- "Transition PROJ-789 to Review"

### Assignments

- "Assign DEMO-123 to john.doe@company.com"
- "Assign TEST-456 to me"
- "Unassign PROJ-789"

## JQL Query Examples

The agent supports full JQL syntax:

```jql
# Single project
project = DEMO

# Filter by assignee
assignee = currentUser()

# Status filter
status = "In Progress"

# Priority filter
priority = High

# Date range
created >= -7d

# Complex queries
project = DEMO AND status = Open AND priority IN (High, Highest)

# Multiple conditions
project = TEST AND assignee = currentUser() AND status != Done
```

## Development

### Project Structure

```
jira-a2a-agent/
├── server.py                    # Main A2A server
├── jira_a2a_executor.py        # A2A protocol executor
├── jira_intelligent_agent.py   # AI agent with Gemini
├── jira_api_client.py          # Jira REST API client
├── client.py                    # Test client
├── requirements.txt            # Dependencies
├── .env.example               # Environment template
├── .env                       # Your credentials (not committed)
└── README.md                  # This file
```

### Adding Custom Functions

To add new Jira operations:

1. **Add API method** in `jira_api_client.py`:
   ```python
   async def your_new_operation(self, params):
       return await self._request("GET", "your/endpoint")
   ```

2. **Add function declaration** in `jira_intelligent_agent.py`:
   ```python
   {
       "name": "your_operation",
       "description": "What it does",
       "parameters": {...}
   }
   ```

3. **Handle in executor**:
   ```python
   elif func_name == "your_operation":
       result = await self.jira_client.your_new_operation(...)
       return self._format_result(result)
   ```

4. **Add skill** to agent card in `server.py`:
   ```python
   AgentSkill(
       id="your_operation",
       name="Your Operation",
       description="Description",
       examples=[...]
   )
   ```

### Testing

```bash
# Test Jira API client directly
python -c "
import asyncio
from jira_api_client import JiraAPIClient

async def test():
    client = JiraAPIClient()
    projects = await client.fetch_projects()
    print(projects)

asyncio.run(test())
"

# Test AI agent
python -c "
import asyncio
from jira_intelligent_agent import JiraIntelligentAgent

async def test():
    agent = JiraIntelligentAgent()
    response = await agent.process_message('List all projects')
    print(response)

asyncio.run(test())
"
```

## Deployment

### Render

1. Create new Web Service
2. Connect your Git repository
3. Configure:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python server.py`
4. Add environment variables from `.env`
5. Deploy

### Heroku

```bash
# Create Procfile
echo "web: python server.py" > Procfile

# Deploy
heroku create your-jira-agent
git push heroku main
heroku config:set JIRA_DOMAIN=...
heroku config:set JIRA_USER_EMAIL=...
# ... set other vars
```

### Docker

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8080
CMD ["python", "server.py"]
```

```bash
docker build -t jira-a2a-agent .
docker run -p 8080:8080 --env-file .env jira-a2a-agent
```

## Troubleshooting

### "Request URL is missing protocol"

Check that `JIRA_DOMAIN` includes `https://`:
```bash
JIRA_DOMAIN=https://yourcompany.atlassian.net  # ✅ Correct
JIRA_DOMAIN=yourcompany.atlassian.net          # ❌ Wrong
```

### "401 Unauthorized"

- Verify your `JIRA_USER_EMAIL` and `JIRA_TOKEN` are correct
- Ensure the API token hasn't expired
- Check that the email matches the Jira account

### "No projects found"

- Verify you have access to at least one Jira project
- Check permissions for your API token user
- Test with Jira web interface first

### Agent not responding

1. Check server logs for errors
2. Verify `GEMINI_API_KEY` is valid
3. Test with simple query: "List all projects"
4. Check network connectivity

## Security Best Practices

1. **Never commit `.env`** - Add to `.gitignore`
2. **Rotate API tokens** periodically
3. **Use HTTPS** in production
4. **Limit Jira token permissions** to minimum required
5. **Monitor API usage** for anomalies

## Contributing

Feel free to submit issues and enhancement requests!

## License

MIT License - See LICENSE file for details

## Support

For issues and questions:
- Check troubleshooting section
- Review logs for error details
- Test with client.py first
- Verify all environment variables are set

## Acknowledgments

- Built with [A2A SDK](https://github.com/ServiceNow/a2a-sdk)
- Powered by [Google Gemini](https://ai.google.dev/)
- Jira REST API v3
