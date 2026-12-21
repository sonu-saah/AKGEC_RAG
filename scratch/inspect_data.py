import json

with open(r'evaluation/live_api_test_results_raw.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"Type of data: {type(data)}")
if isinstance(data, dict):
    print(f"Keys: {list(data.keys())[:10]}")
    sample_key = list(data.keys())[0]
    print(f"Sample [{sample_key}]: {data[sample_key]}")
elif isinstance(data, list):
    print(f"Length: {len(data)}")
    print(f"Sample item: {data[0]}")
