# -*- coding: utf-8 -*-
import asyncio
import re
from playwright.async_api import async_playwright
import time

async def get_balance(page, address):
    """Get balance for a specific address from DeBank"""
    url = f"https://debank.com/profile/{address}"
    
    try:
        await page.goto(url, wait_until='networkidle', timeout=30000)
        await page.wait_for_timeout(3000)  # Wait for page to fully load
        
        # Look for balance elements - DeBank shows total balance in specific class
        balance_selectors = [
            'div[class*="HeaderInfo_totalAssetInner__"]',
            '.HeaderInfo_totalAssetInner__HyrdC',
            'div.HeaderInfo_totalAssetInner__HyrdC',
            'div[class*="totalAssetInner"]'
        ]
        
        balance = None  # Use None to distinguish between "not found" and "found $0"
        for selector in balance_selectors:
            try:
                element = await page.wait_for_selector(selector, timeout=5000)
                if element:
                    # Get the text content of the element
                    text = await element.inner_text()
                    print(f"Debug: Found element with text: '{text}' using selector: {selector}")
                    
                    # The balance is at the beginning before any other text (like -1.96%)
                    # Look for pattern like $620 or $0 at the start
                    match = re.match(r'^\$?(\d+(?:,\d{3})*(?:\.\d{2})?)', text.strip())
                    if match:
                        balance_value = match.group(1).replace(',', '')
                        try:
                            value = float(balance_value)
                            # Accept any valid balance including $0
                            balance = balance_value
                            print(f"Debug: Extracted balance: ${balance}")
                            break
                        except:
                            continue
            except:
                continue
        
        # Only use fallback if we couldn't find any balance at all from the specific selectors
        # Don't override a valid $0 balance found from the main selectors
        if balance is None:
            try:
                await page.wait_for_timeout(2000)
                print(f"Debug: Looking for balance in page content for {address}")
                
                # Try to find balance in page content, but be more conservative
                content = await page.content()
                # Look for patterns like $1,234.56 in the page content, but avoid obvious non-balance values
                matches = re.findall(r'\$[\d,]+\.?\d*', content)
                print(f"Debug: Found {len(matches)} potential balance matches")
                
                if matches:
                    # Filter out likely false positives and take a reasonable value
                    amounts = []
                    for match in matches:
                        clean_amount = match.replace('$', '').replace(',', '')
                        try:
                            amount = float(clean_amount)
                            # Only consider values that could reasonably be portfolio balances
                            # Filter out very small amounts (likely fees) and very large amounts (likely prices)
                            if 0.01 <= amount <= 1000000:
                                amounts.append(amount)
                        except:
                            continue
                    
                    if amounts:
                        # Instead of max, take the most likely balance (could be median or a reasonable value)
                        # For now, still use max but with better filtering
                        balance = str(max(amounts))
                        print(f"Debug: Found filtered max balance: ${balance}")
                    else:
                        print("Debug: No reasonable balance values found in fallback")
                        balance = "0"  # Set to 0 if nothing found
                
                # Also try to take a screenshot for debugging
                await page.screenshot(path=f'debug_{address[:8]}.png')
                print(f"Debug: Screenshot saved as debug_{address[:8]}.png")
                
            except Exception as e:
                print(f"Debug: Error in fallback balance detection: {str(e)}")
                balance = "0"  # Set to 0 if error occurs
        
        # If still None, set to 0
        if balance is None:
            balance = "0"
        
        return float(balance.replace(',', '')) if balance else 0.0
        
    except Exception as e:
        print(f"Error getting balance for {address}: {str(e)}")
        return 0.0

async def main():
    # Read addresses from file
    addresses = []
    try:
        with open('address.txt', 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and '0x' in line:
                    # Extract the address part (starts with 0x)
                    parts = line.split('0x')
                    if len(parts) > 1:
                        address = '0x' + parts[1].strip()
                        addresses.append(address)
    except FileNotFoundError:
        print("address.txt file not found!")
        return
    
    if not addresses:
        print("No addresses found in address.txt")
        return
    
    results = []
    total_balance = 0.0
    
    async with async_playwright() as p:
        # Launch browser
        browser = await p.chromium.launch(headless=True)  # Headless mode - no browser window
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = await context.new_page()
        
        print(f"Processing {len(addresses)} addresses...")
        
        for i, address in enumerate(addresses, 1):
            print(f"Processing address {i}/{len(addresses)}: {address}")
            
            balance = await get_balance(page, address)
            total_balance += balance
            
            result_line = f"Address {i}: {address} - Balance: ${balance:.2f}"
            results.append(result_line)
            print(result_line)
            
            # Add delay between requests to avoid rate limiting
            await asyncio.sleep(2)
        
        await browser.close()
    
    # Write results to file
    with open('result.txt', 'w', encoding='utf-8') as f:
        for result in results:
            f.write(result + '\n')
        f.write('\n' + '='*50 + '\n')
        f.write(f"TOTAL BALANCE: ${total_balance:.2f}\n")
        f.write(f"ADDRESSES PROCESSED: {len(addresses)}\n")
    
    print(f"\nResults saved to result.txt")
    print(f"Total balance across all addresses: ${total_balance:.2f}")

if __name__ == "__main__":
    asyncio.run(main())