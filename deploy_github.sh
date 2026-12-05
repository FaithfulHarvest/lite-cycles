#!/bin/bash

# Lite Cycles - GitHub Pages Deployment Script
echo "🎮 Lite Cycles - GitHub Pages Deployment"
echo "======================================="

# Check if we have a remote origin
if ! git remote get-url origin >/dev/null 2>&1; then
    echo ""
    echo "📝 STEP 1: Create a GitHub Repository"
    echo "1. Go to https://github.com/new"
    echo "2. Repository name: lite-cycles (or your preferred name)"
    echo "3. Make it PUBLIC (required for free GitHub Pages)"
    echo "4. Don't initialize with README"
    echo "5. Click 'Create repository'"
    echo ""
    echo "📝 STEP 2: Connect Your Repository"
    echo "After creating the repo, GitHub will show you commands like:"
    echo "git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git"
    echo "git branch -M main"
    echo "git push -u origin main"
    echo ""
    echo "Run those commands, then come back and run this script again!"
    echo ""
    exit 0
fi

echo "✅ Repository connected!"
echo ""

# Push to GitHub
echo "🚀 Pushing to GitHub..."
git push origin master

if [ $? -eq 0 ]; then
    echo "✅ Code pushed successfully!"
    echo ""
    echo "📝 STEP 3: Enable GitHub Pages"
    echo "1. Go to your repository on GitHub"
    echo "2. Click 'Settings' tab"
    echo "3. Scroll down to 'Pages' section"
    echo "4. Under 'Source', select 'Deploy from a branch'"
    echo "5. Select 'master' branch and '/ (root)' folder"
    echo "6. Click 'Save'"
    echo ""
    echo "🌐 Your game will be available at:"
    echo "https://YOUR_USERNAME.github.io/YOUR_REPO_NAME"
    echo ""
    echo "⏱️  It may take 5-10 minutes for GitHub Pages to deploy"
    echo "🎮 Once deployed, anyone can play your game by visiting the URL!"
else
    echo "❌ Push failed. Make sure you've connected your repository correctly."
fi

