# Solo Entrepreneur Tech Stack Power - Installation Guide

## What I've Created

I've refined your manually created power into a proper Kiro Power with the correct structure and format.

## Power Structure

```
powers/solo-entrepreneur-tech/
├── POWER.md                           # Main documentation with frontmatter
└── steering/                          # Detailed workflow guides
    ├── getting-started.md             # Quick setup and daily workflow
    ├── deployment-checklist.md        # Pre-deployment and deployment procedures
    └── secrets-management.md          # Kiro Secret Store usage
```

## Key Changes Made

### 1. Fixed POWER.md Format
- ✅ Added proper frontmatter with required fields (name, displayName, description)
- ✅ Added keywords for discoverability
- ✅ Removed version field (not part of Kiro Power schema)
- ✅ Clarified this is a Knowledge Base Power (no MCP servers)
- ✅ Added "Available Steering Files" section
- ✅ Improved structure and organization

### 2. Removed power.json
- ❌ Kiro Powers don't use `power.json`
- ✅ All metadata goes in POWER.md frontmatter
- ✅ MCP configuration would go in `mcp.json` (but not needed for Knowledge Base Powers)

### 3. Power Type
This is a **Knowledge Base Power** - pure documentation without MCP server dependencies. It provides best practices, workflows, and guidance for solo entrepreneurs building SaaS applications.

## Installation Instructions

### Option 1: Copy to User Powers Directory (Recommended)

```bash
# Copy the refined power to your user powers directory
cp -r powers/solo-entrepreneur-tech ~/.kiro/powers/

# Or if you want to keep your original and update it:
cp powers/solo-entrepreneur-tech/POWER.md ~/.kiro/powers/solo-entrepreneur-tech/
```

### Option 2: Install via Kiro Powers UI

1. Open Kiro
2. Open Command Palette (Cmd+Shift+P)
3. Search for "Powers" or click the Powers icon
4. Click "Add Custom Power"
5. Select "Local Directory"
6. Enter the full path: `/Users/rameshgnanasekaran/path/to/workspace/powers/solo-entrepreneur-tech`
7. Click "Add"

### Option 3: Keep in Workspace

You can also keep the power in your workspace at `powers/solo-entrepreneur-tech/` and install it from there.

## Using the Power

### Activate the Power

Once installed, activate it:

```
Ask Kiro: "Activate the solo-entrepreneur-tech power"
```

### Read Steering Files

To access detailed guides:

```
Ask Kiro: "Read the getting-started steering file from solo-entrepreneur-tech"
Ask Kiro: "Read the deployment-checklist steering file"
Ask Kiro: "Read the secrets-management steering file"
```

### Example Usage

**For daily development:**
```
"Show me the daily development workflow from solo-entrepreneur-tech"
```

**Before deployment:**
```
"Show me the deployment checklist from solo-entrepreneur-tech"
```

**For secrets management:**
```
"How do I store secrets securely using the solo-entrepreneur-tech power?"
```

## What This Power Provides

### Development Workflows
- Daily development routines
- Code quality standards
- Git workflow patterns
- Testing strategies (TDD approach)

### Testing Strategies
- Unit test patterns
- Integration test setup
- E2E testing with Playwright
- Coverage goals and best practices

### Deployment Procedures
- Pre-deployment checklist
- Step-by-step deployment guide
- Post-deployment verification
- Rollback procedures

### Secrets Management
- Kiro Secret Store usage
- Environment-specific organization
- Rotation schedules
- Security best practices

### Database Management
- Migration procedures
- Backup strategies
- Query optimization
- Schema design patterns

### Infrastructure
- Docker containerization
- AWS resource setup
- Monitoring and observability
- Emergency procedures

## Next Steps

1. **Install the power** using one of the methods above
2. **Activate it** in Kiro
3. **Read the getting-started guide** to set up your environment
4. **Use it daily** for development, testing, and deployment guidance

## Sharing This Power

If you want to share this power with others:

### Via GitHub (Public Repo)
1. Create a public GitHub repository
2. Push the power directory to the repo
3. Others can install via: Repository URL in Kiro Powers UI

### Via Kiro Recommended Powers
Submit to: https://kiro.dev/powers/submit/

## Support

For questions or issues:
1. Check the relevant steering file
2. Review the troubleshooting section in POWER.md
3. Ask Kiro for specific guidance

---

**Power Type:** Knowledge Base Power
**Author:** Ramesh Gnanasekaran
**Version:** 1.0.0
