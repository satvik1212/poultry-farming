#!/bin/bash
echo "🚀 Setting up Poultry Blockchain Project..."

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
echo ⚠️  Please edit .env file with your configuration"

# Install Node dependencies
npm install

echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your configuration"
echo "2. Setup PostgreSQL database"
echo "3. Run: python manage.py migrate"
echo "4. Run: python manage.py createsuperuser"
echo "5. Deploy contract: npx hardhat run scripts/deploy.js --network mumbai"
echo "6. Start server: python manage.py runserver"
