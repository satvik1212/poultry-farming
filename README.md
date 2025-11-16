# 🐔 Blockchain-Enabled Poultry Supply Chain

## Quick Setup

1. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Setup environment:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Setup database:
```bash
python manage.py migrate
python manage.py createsuperuser
```

5. Deploy smart contract:
```bash
npm install
npx hardhat compile
npx hardhat run scripts/deploy.js --network mumbai
# Copy contract address to .env
```

6. Run project:
```bash
# Terminal 1
python manage.py runserver

# Terminal 2
celery -A config worker -l info

# Terminal 3
redis-server
```

## Documentation

Check the `docs/` folder for complete documentation.

## Features

- Blockchain verification
- Automated insurance
- QR tracking
- Real-time notifications
- Supply chain traceability
