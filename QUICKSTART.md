# Quick Start Guide

Get your Jira A2A Agent running in 5 minutes!

## Step 1: Get API Credentials (2 minutes)

### Jira API Token
1. Visit: https://id.atlassian.com/manage-profile/security/api-tokens
2. Click "Create API token"
3. Name it "A2A Agent" and copy the token

### Gemini API Key
1. Visit: https://aistudio.google.com/app/apikey
2. Click "Create API key"
3. Copy the key

## Step 2: Setup Environment (1 minute)

```bash
# Copy environment template
cp .env.example .env

# Edit with your credentials
nano .env
```

Replace these values in `.env`:
```bash
JIRA_DOMAIN=https://YOUR-COMPANY.atlassian.net
JIRA_USER_EMAIL=your-email@company.com
JIRA_TOKEN=paste_your_jira_token_here
GEMINI_API_KEY=paste_your_gemini_key_here
```

## Step 3: Install Dependencies (1 minute)

```bash
# Create virtual environment
python -m venv venv

# Activate it
source venv/bin/activate  # Mac/Linux
# OR
venv\Scripts\activate     # Windows

# Install packages
pip install -r requirements.txt
```

## Step 4: Start the Server (30 seconds)

```bash
python server.py
```

You should see:
```
Starting Jira A2A Agent Server
Host: 0.0.0.0
Port: 8080
Agent Card: http://localhost:8080/.well-known/agent.json
```

## Step 5: Test It! (30 seconds)

Open a new terminal:

```bash
# Activate environment
source venv/bin/activate  # or venv\Scripts\activate

# Run test client
python client.py
```

Try these commands:
```
You: list all projects
You: show me issues assigned to me
You: create a task in [YOUR_PROJECT_KEY]: Test issue
```

## Troubleshooting

❌ **"Request URL is missing protocol"**
- Make sure `JIRA_DOMAIN` starts with `https://`

❌ **"401 Unauthorized"**  
- Double-check your email and API token
- Verify you're using the correct Jira domain

❌ **"No projects found"**
- Ensure your Jira user has access to at least one project
- Log into Jira web UI to verify

## Next Steps

✅ **Working locally?** Great! Now try:
- Different queries (see README.md for examples)
- Creating issues in your projects
- Updating and transitioning issues

✅ **Ready for production?**
1. Deploy to Render/Heroku/AWS
2. Update `PUBLIC_URL` in `.env` to your deployment URL
3. Integrate with ServiceNow AI Agent Studio

## Need Help?

- 📖 Full documentation: See README.md
- 🔍 Examples: Type `examples` in the client
- 🏥 Health check: `python client.py --health`
- 📋 Agent card: `python client.py --card`

Happy automating! 🚀
