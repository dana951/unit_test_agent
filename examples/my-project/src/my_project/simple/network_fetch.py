import requests
from typing import Dict, Any


def fetch_user_profile(user_id: str) -> Dict[str, Any]:
    resp = requests.get(f"https://dummy.example.com/users/{user_id}", timeout=5)
    try:
        resp.raise_for_status()
    except requests.exceptions.RequestException as e:
        return {"status": "error","message": "Exception occurred while fetching user profile"}
    return resp.json()