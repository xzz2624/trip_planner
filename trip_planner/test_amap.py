import os
import httpx
from dotenv import load_dotenv

load_dotenv("config.env")

key = os.getenv("AMAP_API_KEY")

url = "https://restapi.amap.com/v3/geocode/geo"
params = {
    "key": key,
    "address": "杭州"
}

resp = httpx.get(url, params=params, timeout=20.0)
print(resp.status_code)
print(resp.text)