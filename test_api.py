import requests

url = "http://localhost:8001/api/generate-movie/"

files = {
    "file": open(r"D:\mp3songs\jojilife.mp3", "rb")
}

data = {
    "theme": "cyberpunk neon cityscape",
    "lyrics_data": "[]"
}

response = requests.post(url, files=files, data=data)

print("Status Code:", response.status_code)
print(response.text)