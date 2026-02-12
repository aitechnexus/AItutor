# MCP Server Setup Guide

## Current Status ✅

**SQLite Tools**: ✅ Active and working (connected to `./dev.db`)  
**Web Search**: ❌ Disabled (package compatibility issues)  
**GitHub Tools**: ❌ Disabled (package not found in registry)  

## Quick Setup

### 1. SQLite Tools (Already Working ✅)
- **Status**: Active and functional
- **Database**: `./dev.db` (8KB, contains test_table)
- **Available Tools**: read-query, list-tables, describe-table
- **Auto-approved**: Yes

### 2. Web Search (Disabled - Package Issues)
- **Status**: ❌ Disabled due to package compatibility issues
- **Issue**: `@modelcontextprotocol/server-brave-search` doesn't provide executables via uvx
- **Error**: "Package does not provide any executables" - Connection closed (-32000)
- **Solution**: Using built-in web search tools instead of MCP server
- **Note**: You may see reconnection attempts in logs - this is normal for disabled servers

### 3. GitHub Tools (Disabled - Package Not Found)
- **Status**: ❌ Disabled due to package registry issues
- **Issue**: `mcp-server-github` not found in package registry
- **Alternative**: Try `@modelcontextprotocol/server-github@latest` when available
- **Error**: "No solution found when resolving tool dependencies" - Connection closed (-32000)
- **Note**: Package may not be published yet or registry issues

## Environment Setup

Add these to your shell profile (`~/.zshrc`, `~/.bashrc`, or `~/.profile`):

```bash
# MCP Server API Keys (when packages are working)
# export BRAVE_API_KEY="your_brave_api_key_here"
# export GITHUB_PERSONAL_ACCESS_TOKEN="your_github_token_here"

# Reload your shell or run: source ~/.zshrc
```

## Testing MCP Servers

### Test SQLite Tools
```bash
# This should work immediately
sqlite3 dev.db "SELECT name FROM sqlite_master WHERE type='table';"
```

### Test Web Search (currently disabled)
- Web search is temporarily disabled due to package compatibility issues
- We're investigating alternative MCP packages for web search functionality

### Test GitHub Tools (currently disabled)
- GitHub tools are disabled due to package registry issues
- The `mcp-server-github` package is not found in the registry
- We'll update when compatible packages become available

## Troubleshooting

### Common Issues

1. **Environment Variables Not Loaded**
   - Restart your terminal/IDE after setting variables
   - Verify with: `echo $BRAVE_API_KEY`

2. **MCP Server Connection Failed**
   - Check Kiro's MCP panel for connection status
   - Restart Kiro to reload configuration

3. **uvx Command Not Found**
   - Install uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - Add to PATH: `export PATH="$HOME/.local/bin:$PATH"`

4. **Package Does Not Provide Executables**
   - This happens when MCP packages aren't compatible with uvx
   - We've disabled problematic packages and are investigating alternatives
   - SQLite tools work perfectly, other packages have compatibility issues

### Validation Script

Run the validation script to check setup:
```bash
./validate-mcp.sh
```

## MCP Server Details

### SQLite Tools
- **Package**: `mcp-server-sqlite@latest`
- **Purpose**: Database operations for development
- **Tools**: read_query, write_query, create_table, list_tables, describe_table, append_insight

### Web Search (Package Compatibility Issues)
- **Package**: Both `mcp-server-brave-search` and `@modelcontextprotocol/server-brave-search` tested
- **Issue**: Neither package provides executables compatible with uvx
- **Error**: "Package does not provide any executables" followed by connection closure
- **Status**: Permanently disabled - using built-in web search capabilities instead
- **Logs**: You may see periodic reconnection attempts - this is normal behavior for disabled servers

### GitHub Tools
- **Package**: `mcp-server-github@latest`
- **Purpose**: Repository management and code analysis
- **Tools**: search_repositories, get_file_contents, list_issues, create_issue, etc.
- **Permissions**: Depends on token scopes

## Next Steps

1. **Get GitHub Token**: Follow the links above to get your GitHub Personal Access Token
2. **Set Environment Variables**: Add GitHub token to your shell profile
3. **Restart Kiro**: Reload the MCP configuration
4. **Test**: Try using GitHub tools in Kiro chat
5. **Verify**: Check the MCP panel for green connection status
6. **Web Search**: We'll update with a working web search solution soon

## Security Notes

- Keep API keys secure and never commit them to version control
- Use environment variables, not hardcoded values
- Consider using `.env` files for local development
- Rotate tokens periodically for security

---

**Need Help?** Check the MCP panel in Kiro for real-time connection status and error messages.