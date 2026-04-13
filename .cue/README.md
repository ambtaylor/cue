# Cue Configuration

This folder contains Cue configuration for this project.

## Credentials Setup

To enable Jira/GitHub integration:

1. Copy the template:
   ```bash
   cp .cue/credentials.template.json .cue/credentials.local.json
   ```

2. Fill in your credentials in `credentials.local.json`:
   - **Atlassian**: Your Jira instance URL, email, and API token
   - **GitHub**: Your GitHub instance URL, username, and Personal Access Token

3. The `credentials.local.json` file is gitignored and will never be committed.

## Getting Tokens

### Atlassian API Token
1. Go to: https://id.atlassian.com/manage-profile/security/api-tokens
2. Click "Create API token"
3. Copy and paste into `credentials.local.json`

### GitHub Personal Access Token
1. Go to: Settings > Developer settings > Personal access tokens
2. Generate new token with `repo` scope
3. Copy and paste into `credentials.local.json`

## Files

| File | Committed | Description |
|------|-----------|-------------|
| `version.json` | Yes | Version tracking and update source |
| `credentials.template.json` | Yes | Template with placeholder values |
| `credentials.local.json` | No | Your actual credentials (gitignored) |

## Version Sync Configuration

To enable `/update`, configure the `source` field in `version.json`:

```json
{
  "version": "3.0",
  "source": "../cue"
}
```

Use a relative path (recommended) or absolute path to your Cue source clone.
