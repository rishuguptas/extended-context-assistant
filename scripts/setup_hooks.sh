#!/bin/bash
# BMAD Git Hooks Setup

HOOKS_DIR=".git/hooks"
PRE_PUSH_HOOK="$HOOKS_DIR/pre-push"

echo "⚙️ Setting up Git Hooks..."

if [ ! -d "$HOOKS_DIR" ]; then
    echo "❌ .git directory not found. Are you in the project root?"
    exit 1
fi

# Create pre-push hook
cat <<EOF > "$PRE_PUSH_HOOK"
#!/bin/bash
# Pre-push hook: Run quality gate before pushing to remote
sh scripts/run_quality_gate.sh
EOF

chmod +x "$PRE_PUSH_HOOK"

echo "✅ Git Hooks installed! Tests will now run automatically before every 'git push'."
