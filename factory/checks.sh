#!/usr/bin/env bash
# The repo's checks. Exit 0 only when the branch is fit to review.
#
# The gate runs this script from the main checkout with the job's worktree as
# the working directory. Keep it fast, deterministic and non-interactive: no
# watch modes, no prompts, nothing that rewrites files.
set -euo pipefail

echo "Running AuctionScout checks..."

# Install dependencies
echo "Installing dependencies..."
npm ci --prefer-offline

# Run linting
echo "Running ESLint..."
npm run lint

# Run tests
echo "Running tests..."
npm test -- --run

# Build the project
echo "Building project..."
npm run build

echo "All checks passed!"
exit 0