import requests
from bs4 import BeautifulSoup




url="http://spiderx.cc/"

header={
    "user-agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36"
}
response = requests.get(url,headers=header)
response.encoding=response.apparent_encoding

Soup=BeautifulSoup(response.text,"html.parser")

print(Soup)

