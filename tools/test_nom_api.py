import requests
import json

url = "http://127.0.0.1:5000/search"
payload = {
    "nom": "Bidault",
    "prenom": ""
}
headers = {
    "Content-Type": "application/json"
}

try:
    response = requests.post(url, data=json.dumps(payload), headers=headers)
    print(f"Status: {response.status_code}")
    data = response.json()
    if data['nom'] and 'stats' in data['nom']:
        print("Stats found for Bidault:")
        print(data['nom']['stats'])
    else:
        print("No stats found for Bidault.")
except Exception as e:
    print(f"Error: {e}")
