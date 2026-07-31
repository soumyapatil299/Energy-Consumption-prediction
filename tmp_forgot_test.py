import urllib.request, urllib.parse, re
url = 'http://127.0.0.1:5000/forgot-password'
data = urllib.parse.urlencode({'email':'admin@energyprediction.com'}).encode()
req = urllib.request.Request(url, data=data)
resp = urllib.request.urlopen(req)
body = resp.read().decode('utf-8', 'replace')
print('status', resp.status)
print('url', resp.geturl())
print('found_message', 'flash-message' in body)
m = re.search(r'<div class="flash-message flash-([^"]+)">(.*?)</div>', body, re.S)
print('message', m.group(1) if m else 'none')
print('body snippet:', body[:800])
