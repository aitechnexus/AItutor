# Project Cleanup Guide

## Quick Start

### Trigger Automatic Cleanup
Simply say to the agent:
```
"Run code cleanup"
"Clean up the project"
"Execute cleanup workflow"
```

This will trigger the `code-cleanup-manager` hook which will:
1. Identify temporary and duplicate files
2. Archive old documentation
3. Clean up code (unused imports, comments)
4. Generate cleanup report

## Manual Cleanup Commands

### Archive Old Documentation
```bash
# Create archive folder for current month
mkdir -p .kiro/archive/$(date +%Y-%m)

# Move completion reports older than 7 days
find . -maxdepth 1 -name "*_COMPLETE.md" -mtime +7 -exec mv {} .kiro/archive/$(date +%Y-%m)/ \;

# Move implementation summaries
find . -maxdepth 1 -name "*_IMPLEMENTATION*.md" -mtime +7 -exec mv {} .kiro/archive/$(date +%Y-%m)/ \;

# Move summary files
find . -maxdepth 1 -name "*_SUMMARY.md" -mtime +7 -exec mv {} .kiro/archive/$(date +%Y-%m)/ \;
```

### Remove Temporary Files
```bash
# Remove temporary markdown files
rm -f TEMP_*.md DEBUG_*.md TEST_OUTPUT_*.md

# Remove screenshot files (keep only in docs folder)
mkdir -p docs/screenshots
mv *.png docs/screenshots/ 2>/dev/null || true

# Remove Python cache
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete 2>/dev/null || true

# Remove Node modules cache (if needed)
# rm -rf frontend/node_modules/.cache
```

### Clean Up Code
```bash
# Remove unused imports (TypeScript/React)
cd frontend && npx eslint --fix "src/**/*.{ts,tsx}" --rule 'no-unused-vars: error'

# Format code
cd frontend && npm run format

# Python: Remove unused imports
cd backend && autoflake --remove-all-unused-imports --in-place --recursive app/
```

## Files to Keep (Never Delete)

### Essential Documentation
- `README.md` - Project overview
- `PROJECT_STATUS_REPORT.md` - Current state
- `IMMEDIATE_NEXT_STEPS.md` - Next priorities
- `ARCHITECTURE_REVAMP_SUMMARY.md` - Core architecture
- `MULTI_TENANT_STUDENT_ARCHITECTURE.md` - Architecture details

### Configuration Files
- `.kiro/settings/mcp.json` - MCP configuration
- `frontend/package.json` - Frontend dependencies
- `backend/requirements.txt` - Backend dependencies
- `.env.local` - Environment variables
- `tsconfig.json`, `vite.config.ts` - Build configs

### Source Code
- All `.tsx`, `.ts`, `.py`, `.sql` files
- All component files
- All service files
- All test files (active)

### Specs & Steering
- `.kiro/specs/**/*` - All specification files
- `.kiro/steering/**/*` - All steering files
- `.kiro/hooks/**/*` - All hook files

## Files to Archive

### Completion Reports (> 7 days old)
- `*_COMPLETE.md`
- `*_IMPLEMENTATION_COMPLETE.md`
- `*_SUMMARY.md`
- `*_FINAL_REPORT.md`

### Old Analysis Files
- `*_ANALYSIS.md`
- `*_ASSESSMENT.md`
- `*_VALIDATION.md`

### Superseded Documentation
- Old architecture docs (when new version exists)
- Old API documentation (when updated)
- Old test reports

## Cleanup Schedule

### Daily (Automatic via Hook)
- Remove debug console.log statements
- Clean up commented-out code
- Remove unused imports

### Weekly (Manual or Hook)
- Archive completion reports > 7 days
- Consolidate duplicate documentation
- Clean up temporary files
- Update PROJECT_STATUS_REPORT.md

### Monthly
- Review and organize archive
- Update architecture documentation
- Clean up old test data
- Optimize database schemas
- Review and update steering files

## Archive Structure

```
.kiro/archive/
├── 2026-01/
│   ├── FEATURE_X_COMPLETE_2026-01-15.md
│   ├── IMPLEMENTATION_Y_2026-01-20.md
│   └── INDEX.md
├── 2026-02/
│   ├── FEATURE_Z_COMPLETE_2026-02-01.md
│   ├── TUTORIAL_PAGES_COMPLETE_2026-02-12.md
│   └── INDEX.md
└── INDEX.md (master index)
```

## Cleanup Checklist

### Before Cleanup
- [ ] Commit all current changes to git
- [ ] Ensure all tests pass
- [ ] Backup important files if unsure

### During Cleanup
- [ ] Create monthly archive folder
- [ ] Move old completion reports
- [ ] Remove temporary files
- [ ] Clean up commented code
- [ ] Remove unused imports
- [ ] Consolidate duplicate docs

### After Cleanup
- [ ] Verify project still builds
- [ ] Run tests to ensure nothing broken
- [ ] Update PROJECT_STATUS_REPORT.md
- [ ] Commit cleanup changes
- [ ] Generate cleanup report

## Cleanup Report Template

```markdown
# Cleanup Report - [Date]

## Files Archived
- [List of files moved to archive]

## Files Deleted
- [List of files permanently removed]

## Code Improvements
- Removed X unused imports
- Cleaned Y commented code blocks
- Formatted Z files

## Metrics
- Files before: X
- Files after: Y
- Reduction: Z%
- Estimated token savings: ~N tokens per session

## Next Cleanup
- Scheduled for: [Date]
- Focus areas: [List]
```

## Troubleshooting

### "I accidentally archived an important file"
```bash
# Restore from archive
cp .kiro/archive/YYYY-MM/FILENAME.md ./
```

### "Cleanup broke my build"
```bash
# Restore from git
git checkout -- .

# Or restore specific file
git checkout -- path/to/file
```

### "I need to find an old document"
```bash
# Search in archive
grep -r "search term" .kiro/archive/

# List all archived files
find .kiro/archive/ -type f -name "*.md"
```

## Best Practices

1. **Always commit before cleanup** - Safety first
2. **Archive, don't delete** - Keep history
3. **Use the hook** - Automate when possible
4. **Review before confirming** - Check what will be removed
5. **Keep it regular** - Weekly cleanup prevents buildup
6. **Document decisions** - Update INDEX.md in archive
7. **Test after cleanup** - Ensure nothing broke

## Hook Usage

### Enable/Disable Hook
```bash
# The hook is user-triggered, so it only runs when you ask
# No need to enable/disable
```

### Trigger Hook
Just say to the agent:
- "Run code cleanup"
- "Clean up unwanted files"
- "Execute cleanup workflow"
- "Archive old documentation"

### Hook Configuration
Edit `.kiro/hooks/code-cleanup-manager.kiro.hook` to customize:
- Cleanup targets
- Preservation rules
- Archive location
- Reporting format

## Credits & Token Savings

### Typical Savings
- **Before cleanup**: 50-100 files in root, 50K-100K tokens per session
- **After cleanup**: 10-20 files in root, 10K-20K tokens per session
- **Savings**: 60-80% reduction in token usage

### Cost Impact
- Fewer files = Less context to load
- Less context = Fewer tokens
- Fewer tokens = Lower API costs
- Lower costs = More development budget

## Support

For issues or questions:
1. Check this guide first
2. Review `.kiro/steering/context-preservation.md`
3. Check hook configuration in `.kiro/hooks/`
4. Ask the agent for help

---

**Last Updated**: 2026-02-12
**Version**: 1.0.0
