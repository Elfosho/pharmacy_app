#!/bin/bash

# Railway deployment script
echo "Starting Railway deployment..."

# Install dependencies with error handling
pip install --no-cache-dir -r requirements.txt

# Create necessary directories
mkdir -p /app/data/uploads
mkdir -p /app/public/uploads
mkdir -p /app/server/data

# Set permissions
chmod 755 /app/data/uploads
chmod 755 /app/public/uploads

# Start the application
echo "Starting application on port $PORT..."
python run.py
