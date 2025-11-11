#!/bin/bash
# Update .env file with new database configuration

ENV_FILE=".env"

# Check if .env exists
if [ ! -f "$ENV_FILE" ]; then
    echo "Creating .env file..."
    touch "$ENV_FILE"
fi

# Add DATABASE_URL if not exists or update it
if grep -q "^DATABASE_URL=" "$ENV_FILE"; then
    # Update existing DATABASE_URL
    sed -i '' 's|^DATABASE_URL=.*|DATABASE_URL=postgresql://postgres:attar123@localhost:5432/medicalai|' "$ENV_FILE"
    echo "✅ Updated DATABASE_URL"
else
    # Add DATABASE_URL
    echo "" >> "$ENV_FILE"
    echo "# Database Configuration" >> "$ENV_FILE"
    echo "DATABASE_URL=postgresql://postgres:attar123@localhost:5432/medicalai" >> "$ENV_FILE"
    echo "✅ Added DATABASE_URL"
fi

# Update POSTGRES_DATABASE if exists
if grep -q "^POSTGRES_DATABASE=" "$ENV_FILE"; then
    sed -i '' 's|^POSTGRES_DATABASE=.*|POSTGRES_DATABASE=medicalai|' "$ENV_FILE"
    echo "✅ Updated POSTGRES_DATABASE to medicalai"
fi

echo ""
echo "✅ .env file updated successfully!"
echo ""
echo "Current DATABASE_URL:"
grep "^DATABASE_URL=" "$ENV_FILE" || echo "DATABASE_URL not found"
