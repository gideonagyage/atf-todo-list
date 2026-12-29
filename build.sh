#!/usr/bin/env bash
# Run by Render on every deploy.
set -o errexit
cd frontend && npm ci && npm run build && cd ..
pip install -r backend/requirements.txt
cd backend
python manage.py collectstatic --no-input
python manage.py migrate
python manage.py seed_demo
