# DeFi Balance Checker

A Python script that checks cryptocurrency wallet balances using DeBank's web interface.

## Dependencies

Install the required packages:

```bash
pip install playwright asyncio
```

After installing playwright, you need to install the browser:

```bash
playwright install chromium
```

## Usage

1. Add your wallet addresses to `address.txt` (one per line, format: `0x...`)
2. Run the script:

```bash
python main.py
```

3. Results will be saved to `result.txt` with individual balances and total sum

## Files

- `main.py` - Main script
- `address.txt` - Input file with wallet addresses
- `result.txt` - Output file with balance results

The script processes addresses sequentially with delays to avoid rate limiting.