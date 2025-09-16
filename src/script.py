import requests
import os
import time
import pandas as pd
from datetime import datetime

from dotenv import load_dotenv
load_dotenv()

POLYGON_API_KEY = os.getenv("POLYGON_API_KEY")

LIMIT = 1000

url = f'https://api.polygon.io/v3/reference/tickers?market=stocks&active=true&order=asc&limit={LIMIT}&sort=ticker&apiKey={POLYGON_API_KEY}'

print("Making initial API request...")
response = requests.get(url)
tickers = []

# Check if the request was successful
print(f"Status Code: {response.status_code}")

# Handle rate limiting on initial request
if response.status_code == 429:
    print("Rate limited on initial request! Waiting 60 seconds...")
    time.sleep(60)
    response = requests.get(url)

if response.status_code != 200:
    print(f"API Error: Status {response.status_code}")
    print(f"Response: {response.text}")
    exit(1)

data = response.json()
print(f"Response data keys: {list(data.keys())}")

# Check if 'results' key exists
if 'results' not in data:
    print(f"Expected 'results' key not found in response. Available keys: {list(data.keys())}")
    print(f"Response: {data}")
    exit(1)

print(f"Successfully retrieved {len(data['results'])} tickers from initial request")

# Add initial tickers to the list
for ticker in data['results']:
    tickers.append(ticker)

while 'next_url' in data:
    print('requesting next page', data['next_url'])
    
    # Add delay to avoid rate limiting
    # Wait 1 second between requests
    time.sleep(1)  
    
    response = requests.get(data['next_url'] + f'&apiKey={POLYGON_API_KEY}')
    
    # Check if the pagination request was successful
    if response.status_code == 429:
        print("Rate limited! Waiting 60 seconds before retrying...")
        time.sleep(60)  # Wait 60 seconds for rate limit to reset
        response = requests.get(data['next_url'] + f'&apiKey={POLYGON_API_KEY}')
        
    if response.status_code != 200:
        print(f"Pagination request failed with status {response.status_code}")
        print(f"Response: {response.text}")
        break
        
    data = response.json()
    print(f"Retrieved {len(data.get('results', []))} tickers from this page")
    
    # Check if 'results' key exists in pagination response
    if 'results' not in data:
        print(f"Expected 'results' key not found in pagination response. Available keys: {list(data.keys())}")
        break
        
    for ticker in data['results']:
        tickers.append(ticker)

print(f"Total tickers collected: {len(tickers)}")

# Define the schema based on the example ticker
example_ticker = {'ticker': 'ZYME', 'name': 'Zymeworks Inc.', 'market': 'stocks', 
    'locale': 'us', 'primary_exchange': 'XNAS', 'type': 'CS', 'active': True, 
    'currency_name': 'usd', 'cik': '0001937653', 'composite_figi': 'BBG019XSYC89', 
    'share_class_figi': 'BBG019XSYC98', 
    'last_updated_utc': '2025-09-16T06:05:51.698590931Z'}

# Convert tickers list to DataFrame
if tickers:
    df = pd.DataFrame(tickers)
    
    # Ensure all columns from the example schema are present
    expected_columns = list(example_ticker.keys())
    
    # Add missing columns with None values if they don't exist
    for col in expected_columns:
        if col not in df.columns:
            df[col] = None
    
    # Reorder columns to match the example schema
    df = df[expected_columns]
    
    # Create data directory if it doesn't exist
    data_dir = "data"
    os.makedirs(data_dir, exist_ok=True)
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"tickers_{timestamp}.parquet"
    filepath = os.path.join(data_dir, filename)
    
    # Write to Parquet file
    df.to_parquet(filepath, index=False)
    print(f"Successfully saved {len(df)} tickers to {filepath}")
    print(f"Schema: {list(df.columns)}")
    print(f"Data types: {df.dtypes.to_dict()}")
    
    # Show sample of the data
    print("\nSample data:")
    print(df.head())
    
else:
    print("No tickers collected to save.")


