# How to Create a Pull Request (PR) for Data Management & Ingestion

## Step-by-Step Guide

### 1. Initialize Git Repository (if not already done)
```bash
cd /Users/apple/Documents/MedicalAI
git init
git add .gitignore
git commit -m "Initial commit: Add .gitignore"
```

### 2. Create Feature Branch
```bash
git checkout -b feature/data-management-ingestion
```

### 3. Stage Your Changes
```bash
# Add specific files for this feature
git add backend/api/routes/upload.py
git add backend/services/data_management.py
git add backend/services/pii_service.py
git add backend/config.py
git add backend/utils/upload_validator.py
git add docs/PR_DATA_MANAGEMENT.md

# Or add all changes
git add .
```

### 4. Create Commit with Descriptive Message
```bash
git commit -m "feat: Implement Data Management & Ingestion (FR-001 to FR-006)

Features:
- FR-001: CSV/Excel file upload support up to 100MB
- FR-002: Automatic file validation and structure verification
- FR-003: PII detection and redaction (names, emails, phones)
- FR-004: Batch processing with real-time progress tracking
- FR-005: Upload history with status monitoring
- FR-006: Data mapping & validation with flexible column names

Technical Details:
- File type and size validation
- Schema validation with column mapping (handles underscore/space variants)
- PII redaction using Presidio (with regex fallback)
- Batch processing with statistics
- Upload history endpoint

Files:
- backend/api/routes/upload.py: Upload endpoints
- backend/services/data_management.py: File processing logic
- backend/services/pii_service.py: PII redaction service
- backend/config.py: Configuration (MAX_FILE_SIZE, ALLOWED_EXTENSIONS)
- backend/utils/upload_validator.py: Validation utility

Testing:
- Manual testing via curl/Postman
- Scripts: scripts/data/upload_data.py, scripts/data/reprocess_data.py"
```

### 5. Push Branch to Remote Repository
```bash
# If remote doesn't exist, add it first
git remote add origin <your-repository-url>

# Push the branch
git push -u origin feature/data-management-ingestion
```

### 6. Create Pull Request on GitHub/GitLab

#### On GitHub:
1. Go to your repository on GitHub
2. Click "Pull Requests" tab
3. Click "New Pull Request"
4. Select base branch (usually `main` or `master`)
5. Select your feature branch: `feature/data-management-ingestion`
6. Fill in PR details:
   - **Title**: `feat: Implement Data Management & Ingestion (FR-001 to FR-006)`
   - **Description**: Copy content from `docs/PR_DATA_MANAGEMENT.md`
7. Add reviewers if needed
8. Click "Create Pull Request"

#### On GitLab:
1. Go to your repository on GitLab
2. Click "Merge Requests" → "New Merge Request"
3. Select source branch: `feature/data-management-ingestion`
4. Select target branch: `main` or `master`
5. Fill in MR details (same as GitHub)
6. Click "Create Merge Request"

### 7. PR Description Template

```markdown
## Overview
This PR implements comprehensive data management and ingestion capabilities for the Medical AI Platform.

## Features Implemented
- ✅ FR-001: CSV/Excel file upload support (up to 100MB)
- ✅ FR-002: Automatic file validation and structure verification
- ✅ FR-003: PII detection and redaction (names, emails, phones)
- ✅ FR-004: Batch processing with real-time progress tracking
- ✅ FR-005: Upload history with status monitoring
- ✅ FR-006: Data mapping & validation with flexible column names

## Testing
- [x] Manual testing completed
- [x] File upload tested with CSV and Excel files
- [x] PII redaction verified
- [x] Schema validation tested

## Files Changed
- `backend/api/routes/upload.py`
- `backend/services/data_management.py`
- `backend/services/pii_service.py`
- `backend/config.py`
- `backend/utils/upload_validator.py`

## Checklist
- [x] Code follows project style guidelines
- [x] Tests pass locally
- [x] Documentation updated
- [x] No breaking changes
```

## Quick Commands Summary

```bash
# 1. Create branch
git checkout -b feature/data-management-ingestion

# 2. Make changes (already done)

# 3. Stage changes
git add backend/api/routes/upload.py backend/services/data_management.py backend/services/pii_service.py backend/config.py backend/utils/upload_validator.py

# 4. Commit
git commit -m "feat: Implement Data Management & Ingestion (FR-001 to FR-006)"

# 5. Push
git push -u origin feature/data-management-ingestion

# 6. Create PR on GitHub/GitLab web interface
```

## Current Status

✅ **Branch Created**: `feature/data-management-ingestion`
✅ **Files Staged**: Ready for commit
✅ **Commit Message**: Prepared
✅ **PR Documentation**: Created in `docs/PR_DATA_MANAGEMENT.md`

## Next Steps

1. Review the staged files: `git status`
2. Commit the changes: Use the commit message above
3. Push to remote: `git push -u origin feature/data-management-ingestion`
4. Create PR on GitHub/GitLab using the template above

