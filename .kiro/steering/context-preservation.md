---
inclusion: auto
---

# Context Preservation & Credit Optimization

## CRITICAL: Automatic Cleanup Required

**ALWAYS execute cleanup after completing features:**
1. Archive *_COMPLETE.md files immediately
2. Move screenshots to docs/screenshots/
3. Remove temporary files
4. Keep root directory minimal (< 15 files)

## Purpose
This steering file enforces efficient context management to minimize token usage and API credits. All rules are MANDATORY and applied automatically.

## Core Principles

### 1. Context Hierarchy (What to Remember)

**CRITICAL CONTEXT** (Always maintain):
- Current project architecture (multi-tenant SaaS, MCP-first)
- Active user role and permissions
- Current task/feature being worked on
- Recent changes in the last session
- Key technical decisions (e.g., JWT auth, RLS, ABAC)

**IMPORTANT CONTEXT** (Reference when needed):
- Database schema structure
- API endpoint patterns
- Component hierarchy
- MCP tool implementations
- Tenant isolation patterns

**REFERENCE CONTEXT** (Look up on demand):
- Detailed implementation of completed features
- Historical decisions and rationale
- Archived documentation
- Old test results

### 2. File Organization Strategy

**Active Development Files** (Keep in workspace root):
- `PROJECT_STATUS_REPORT.md` - Current state
- `IMMEDIATE_NEXT_STEPS.md` - What's next
- `ARCHITECTURE_REVAMP_SUMMARY.md` - Core architecture

**Archive Candidates** (Move to `.kiro/archive/`):
- Completion reports older than 7 days
- Duplicate documentation
- Superseded implementation guides
- Old test reports
- Temporary analysis files

**Never Archive**:
- Source code files
- Configuration files
- Active specs in `.kiro/specs/`
- Active steering files in `.kiro/steering/`
- Database schemas
- Current test files

### 3. Documentation Consolidation

**Instead of Multiple Files**:
```
FEATURE_A_COMPLETE.md
FEATURE_A_IMPLEMENTATION.md
FEATURE_A_SUMMARY.md
FEATURE_A_FINAL_REPORT.md
```

**Use Single Consolidated File**:
```
FEATURE_A_COMPLETE.md (with all relevant info)
```

**Consolidation Rules**:
- Merge similar documentation into single files
- Keep only the most recent and comprehensive version
- Archive older versions with timestamps
- Update references in other files

### 4. Code Cleanup Patterns

**Remove Automatically**:
```typescript
// Commented-out code older than current session
// console.log('debug info')
// Old implementation attempts
// Unused imports
// Empty placeholder functions
```

**Keep**:
```typescript
// TODO: Important future work
// FIXME: Known issue to address
// NOTE: Critical context for maintainers
// Active commented code for A/B testing
```

### 5. Credit Optimization Strategies

**Reduce Token Usage**:
1. **Avoid Re-reading**: Don't re-read files unnecessarily
2. **Use Targeted Reads**: Read specific functions/classes instead of entire files
3. **Leverage Context**: Reference previous conversation context
4. **Batch Operations**: Combine multiple small changes into one operation
5. **Smart Diagnostics**: Use getDiagnostics instead of running compilers

**Efficient Tool Usage**:
```typescript
// ❌ WASTEFUL
readFile('large-file.tsx')
readFile('large-file.tsx') // Reading again
readFile('large-file.tsx') // And again!

// ✅ EFFICIENT
readCode('large-file.tsx', { selector: 'ComponentName' })
// Make changes
// Don't re-read unless necessary
```

**Avoid Redundant Operations**:
- Don't run tests after every small change
- Don't re-validate already validated code
- Don't re-read files to "verify" changes
- Trust tool success messages

### 6. Session Context Management

**At Session Start**:
1. Read PROJECT_STATUS_REPORT.md ONLY
2. Check conversation history for context
3. Identify active task from user message
4. DO NOT read other files until needed

**During Session**:
1. Maintain mental model of changes
2. Reference previous responses in conversation
3. Read files ONCE only when making changes
4. Use conversation context for verification
5. NEVER re-read files to verify

**At Session End (AUTOMATIC)**:
1. Archive any *_COMPLETE.md files created
2. Move any screenshots to docs/screenshots/
3. Remove temporary files
4. Update PROJECT_STATUS_REPORT.md if major changes
5. Keep root directory clean (< 15 files)

### 7. Conversation Context Utilization

**Leverage Previous Messages**:
```
User: "Fix the login bug"
Agent: [reads files, makes fix, shows code]

User: "Now add validation"
Agent: ✅ Reference previous code from conversation
       ❌ Don't re-read entire file again
```

**Context Carryover**:
- File contents shown in previous messages
- Code changes already discussed
- Decisions already made
- Errors already seen

### 8. Smart File Reading

**Use Appropriate Tools**:
```typescript
// For code structure
readCode('file.tsx') // Gets signatures, not full content

// For specific function
readCode('file.tsx', { selector: 'functionName' })

// For multiple related files
readMultipleFiles(['file1.tsx', 'file2.tsx'])

// For full content (only when needed)
readFile('file.tsx')
```

**Reading Priorities**:
1. Check conversation history first
2. Use readCode for structure
3. Use targeted selectors for specific code
4. Use readFile only when full content needed
5. Never read the same file twice in one session

### 9. Archive Management

**Archive Location**: `.kiro/archive/YYYY-MM/`

**Archive Naming**:
```
.kiro/archive/2026-02/
  ├── FEATURE_X_COMPLETE_2026-02-01.md
  ├── IMPLEMENTATION_REPORT_2026-02-05.md
  └── OLD_ARCHITECTURE_2026-02-10.md
```

**Archive Triggers**:
- Feature completed > 7 days ago
- Documentation superseded by newer version
- Temporary analysis files no longer needed
- Duplicate or redundant files

**Archive Process**:
1. Create monthly archive folder
2. Move files with timestamp suffix
3. Update any references in active files
4. Keep archive index in `.kiro/archive/INDEX.md`

### 10. Cleanup Checklist

**Weekly Cleanup** (Run code-cleanup-manager hook):
- [ ] Archive completion reports > 7 days old
- [ ] Consolidate duplicate documentation
- [ ] Remove temporary markdown files
- [ ] Clean commented-out code
- [ ] Remove unused imports
- [ ] Update PROJECT_STATUS_REPORT.md
- [ ] Verify all tests still pass

**Monthly Cleanup**:
- [ ] Review and consolidate archive
- [ ] Update architecture documentation
- [ ] Remove obsolete steering files
- [ ] Clean up old test data
- [ ] Optimize database schemas

## Implementation Guidelines

### For the Agent

**Before Reading Files**:
1. Check if content is in conversation history
2. Check if you already know the structure
3. Determine if you really need full content
4. Use most specific tool available

**Before Running Commands**:
1. Check if output is already known
2. Batch multiple operations
3. Use ignoreWarning: true always
4. Trust success messages

**Before Creating Documentation**:
1. Check if similar doc already exists
2. Consider updating existing doc instead
3. Use clear, consolidated naming
4. Plan for future archival

### For the User

**Trigger Cleanup Hook**:
```
"Run code cleanup" or "Clean up the project"
```

**Manual Cleanup**:
```bash
# Archive old completion reports
mkdir -p .kiro/archive/$(date +%Y-%m)
mv *_COMPLETE.md .kiro/archive/$(date +%Y-%m)/

# Remove temporary files
rm -f TEMP_*.md DEBUG_*.md TEST_OUTPUT_*.md
```

## Credit Savings Estimate

**Typical Session Without Optimization**:
- File reads: 50-100 files × 2-3 times = 150-300 reads
- Token usage: ~50,000-100,000 tokens
- Cost: High

**Optimized Session**:
- File reads: 10-20 files × 1 time = 10-20 reads
- Token usage: ~10,000-20,000 tokens
- Cost: 5-10× lower

**Savings Per Session**: 60-80% reduction in token usage

## Best Practices Summary

1. ✅ **DO**: Use conversation context
2. ✅ **DO**: Read files once per session
3. ✅ **DO**: Use targeted code reading
4. ✅ **DO**: Archive old documentation AUTOMATICALLY
5. ✅ **DO**: Consolidate similar files
6. ✅ **DO**: Trust tool success messages
7. ✅ **DO**: Execute cleanup at session end

8. ❌ **DON'T**: Re-read files unnecessarily
9. ❌ **DON'T**: Create duplicate documentation
10. ❌ **DON'T**: Run redundant validations
11. ❌ **DON'T**: Keep temporary files
12. ❌ **DON'T**: Ignore cleanup opportunities
13. ❌ **DON'T**: Create verbose summaries
14. ❌ **DON'T**: Leave completion reports in root

## Automatic Cleanup Enforcement

**MANDATORY: After completing ANY feature:**

```bash
# 1. Archive completion report
mv FEATURE_NAME_COMPLETE.md .kiro/archive/$(date +%Y-%m)/completion-reports/

# 2. Move screenshots
mv *.png docs/screenshots/ 2>/dev/null || true

# 3. Remove temporary files
rm -f TEMP_*.md DEBUG_*.md TEST_OUTPUT_*.md

# 4. Update archive index
echo "- FEATURE_NAME_COMPLETE.md" >> .kiro/archive/$(date +%Y-%m)/INDEX.md
```

**Execute silently with ignoreWarning: true. No approval needed.**

## Monitoring & Metrics

**Track These Metrics**:
- Files read per session
- Duplicate file reads
- Documentation file count
- Archive size growth
- Token usage per session

**Target Metrics**:
- < 20 file reads per session
- 0 duplicate reads
- < 10 active documentation files
- Monthly archive rotation
- < 20,000 tokens per session

## Conclusion

Efficient context management is crucial for:
- Reducing API costs
- Faster development cycles
- Better agent performance
- Cleaner codebase
- Easier maintenance

Use the code-cleanup-manager hook regularly and follow these guidelines to maintain an optimized development environment.
