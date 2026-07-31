import urllib.request, urllib.parse
url='http://127.0.0.1:5000/forgot-password'
data=urllib.parse.urlencode({'email':'admin@energyprediction.com'}).encode()
req=urllib.request.Request(url,data=data)
resp=urllib.request.urlopen(req)
body=resp.read().decode('utf-8','replace')
idx=body.find('flash-message')
print('status', resp.status)
print('url', resp.geturl())
print('idx', idx)
print(body[idx:idx+400])
