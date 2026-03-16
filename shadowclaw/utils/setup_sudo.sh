#!/bin/bash

# setup_sudo.py - Helper script for ShadowClaw sudo configuration

echo "Checking sudo status..."
if sudo -n true 2>/dev/null; then
    echo "✅ Passwordless sudo is already enabled for $(whoami)."
    exit 0
fi

echo "❌ Passwordless sudo is NOT enabled for $(whoami)."
echo ""
echo "To give ShadowClaw (the user '$(whoami)') root access without prompts,"
echo "you need to add a line to your sudoers file."
echo ""
echo "Run the following command in your terminal:"
echo ""
echo "echo '$(whoami) ALL=(ALL) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/shadowclaw"
echo ""
echo "After running this, ShadowClaw will be able to execute privileged commands autonomously."
