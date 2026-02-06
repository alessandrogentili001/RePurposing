#!/bin/bash

# Configuration
export TRANSFORMERS_OFFLINE=1
export HF_HUB_OFFLINE=1

# Determine Project Root
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$DIR")"

echo "--- 🏠 Running Local Pipeline ---"
echo "Project Root: $PROJECT_ROOT"

# Check if venv is active
if [[ "$VIRTUAL_ENV" == "" ]]; then
    # clean source venv/bin/activate
    if [ -d "$PROJECT_ROOT/venv" ]; then
        echo "   🔌 Activating venv..."
        source "$PROJECT_ROOT/venv/bin/activate"
    else
        echo "   ⚠️  No venv found. Please create one with 'python -m venv venv' and install requirements."
        # Attempting checking dependencies available globally?
        # Proceeding anyway
    fi
fi

# Run Main
# Pass arguments to main.py (e.g. url or local dir)
cd "$PROJECT_ROOT"
python main.py "$@"

echo "--- ✅ Run Complete ---"
