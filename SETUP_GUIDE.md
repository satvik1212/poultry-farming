# Complete Setup Guide

## Prerequisites
- Python 3.10+
- PostgreSQL 14+
- Redis
- Node.js 16+

## Step-by-Step Setup

### 1. Run automatic setup
```bash
./setup.sh
```

### 2. Configure Database
Create PostgreSQL database:
```sql
CREATE DATABASE poultry_blockchain;
```

### 3. Edit .env file
Update with your actual values:
- SECRET_KEY
- Database credentials
- Blockchain API keys
- Private keys

### 4. Run migrations
```bash
python manage.py migrate
python manage.py createsuperuser
```

### 5. Deploy Smart Contract
```bash
npx hardhat compile
npx hardhat run scripts/deploy.js --network mumbai
```

Copy the deployed contract address to .env

### 6. Start Services
```bash
# Terminal 1: Django
python manage.py runserver

# Terminal 2: Celery
celery -A config worker -l info

# Terminal 3: Redis
redis-server
```

Visit: http://localhost:8000/admin

## Next Steps

1. Check the artifacts folder for complete code files
2. Copy models, views, serializers from provided files
3. Copy smart contract to blockchain/contracts/
4. Copy web3_client.py to blockchain/
5. Test API endpoints

## Need Help?

Check the complete documentation in the artifacts provided.
