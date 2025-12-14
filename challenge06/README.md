# Sepolia transaction internal-call analyzer

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# edit .env to set API_URL (and optionally PRIVATE_KEY)
```

## Run
```bash
python tx_analyzer.py 0xYOUR_TX_HASH
```

The script verifies there exists an **internal** call (depth >= 1) to:
- `0x3819c7071f2bc39c83187bf5b5aea79fa3e37c42`

with calldata selector matching:
- `registerData(bytes32,bytes32,address,address)`
