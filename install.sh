#!/bin/sh
# Copies the skill and agent into ~/.claude so they work in every project.
set -eu
root="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$HOME/.claude/skills" "$HOME/.claude/agents"
for s in zwift-coach zwift-coach-app; do rm -rf "$HOME/.claude/skills/$s"; cp -R "$root/skills/$s" "$HOME/.claude/skills/$s"; done
cp "$root/agents/zwift-coach.md" "$HOME/.claude/agents/zwift-coach.md"
echo "Installed the zwift-coach and zwift-coach-app skills and the agent."
