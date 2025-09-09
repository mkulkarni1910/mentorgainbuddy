# Git Setup Guide for AI Mentor Buddy

## Prerequisites

First, install Xcode command line tools (required for Git on macOS):

```bash
xcode-select --install
```

## Local Git Repository Setup

1. **Initialize Git repository** (run this in the project directory):
```bash
git init
git branch -M main
```

2. **Add all files to Git**:
```bash
git add .
```

3. **Create initial commit**:
```bash
git commit -m "Initial commit: AI Mentor Buddy CTA project

- Complete backend API framework with FastAPI
- React-based frontend CTA widget
- Database schema for mentor-mentee platform integration
- Docker configurations for development and production
- Comprehensive documentation and deployment guides
- Ready for AI service integration"
```

## GitHub Repository Setup

### Option 1: Using GitHub Web Interface

1. Go to [GitHub](https://github.com) and sign in
2. Click the "+" icon in the top right corner
3. Select "New repository"
4. Fill in the repository details:
   - **Repository name**: `ai-mentor-buddy`
   - **Description**: `AI-powered CTA chatbot for mentor-mentee platforms`
   - **Visibility**: Choose Public or Private
   - **DO NOT** initialize with README, .gitignore, or license (we already have these)
5. Click "Create repository"

### Option 2: Using GitHub CLI (if you have it installed)

```bash
# Install GitHub CLI first if you haven't
# brew install gh

# Login to GitHub
gh auth login

# Create repository
gh repo create ai-mentor-buddy --public --description "AI-powered CTA chatbot for mentor-mentee platforms"
```

## Connect Local Repository to GitHub

After creating the GitHub repository, connect your local repository:

```bash
# Add the remote repository (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/ai-mentor-buddy.git

# Push the code to GitHub
git push -u origin main
```

## Verify Setup

Check that everything is connected properly:

```bash
git remote -v
git status
```

You should see:
```
origin  https://github.com/YOUR_USERNAME/ai-mentor-buddy.git (fetch)
origin  https://github.com/YOUR_USERNAME/ai-mentor-buddy.git (push)
```

## Future Git Workflow

For ongoing development:

```bash
# Check current status
git status

# Add changes
git add .

# Commit changes
git commit -m "Descriptive commit message"

# Push to GitHub
git push
```

## Branch Strategy (Recommended)

For a production project, consider using feature branches:

```bash
# Create a new feature branch
git checkout -b feature/document-management

# Work on your feature, then commit
git add .
git commit -m "Implement document upload functionality"

# Push feature branch
git push -u origin feature/document-management

# Create pull request on GitHub, then merge to main
```

## Environment Security

**IMPORTANT**: The `.env` file is already in `.gitignore` and will NOT be committed to Git. This is for security - never commit API keys or sensitive data to version control.

For production deployment, you'll need to:
1. Set environment variables directly in your deployment platform
2. Use secret management services
3. Update the `.env` file on the server manually

## Repository Structure

Your GitHub repository will have this structure:

```
ai-mentor-buddy/
├── .gitignore              # Excludes sensitive files
├── README.md               # Project overview
├── package.json            # Root package configuration
├── docker-compose.yml      # Development setup
├── backend/                # FastAPI backend
├── frontend/               # React CTA widget
├── docs/                   # Documentation
├── scripts/                # Utility scripts
└── config/                 # Configuration files
```

## Troubleshooting

### If Git commands fail:
1. Make sure Xcode command line tools are installed: `xcode-select --install`
2. Verify Git is installed: `git --version`
3. Check if you're in the right directory: `pwd`

### If push to GitHub fails:
1. Check remote URL: `git remote -v`
2. Verify GitHub repository exists and you have access
3. Make sure you're authenticated with GitHub

### Authentication Issues:
You might need to use a personal access token instead of password:
1. Go to GitHub Settings > Developer settings > Personal access tokens
2. Generate a new token with repo permissions
3. Use the token as your password when prompted

## Next Steps

Once your repository is set up:

1. **Update README**: Add your specific setup instructions and API keys needed
2. **Set up CI/CD**: Consider GitHub Actions for automated testing and deployment
3. **Add collaborators**: If working with a team
4. **Set up branch protection**: For main branch in production environments
5. **Add issue templates**: For bug reports and feature requests

Your project is now ready for collaborative development and deployment!
