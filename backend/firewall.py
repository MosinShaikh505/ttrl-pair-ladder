"""Bounded local request guard. Does not replace a network firewall or TLS proxy."""
import os,threading,time,urllib.parse
from collections import OrderedDict
class RequestGuard:
 def __init__(self,hosts=None,clock=time.monotonic):
  self.hosts=set(hosts or os.environ.get('TTRL_ALLOWED_HOSTS','127.0.0.1,localhost,::1').split(','));self.clock=clock;self.lock=threading.Lock();self.buckets=OrderedDict()
 def allowed_host(self,value):
  try:
   if not value or any(x in value for x in ('/','@','\\',',',' ', '\t')):return False
   parsed=urllib.parse.urlsplit('//'+value);port=parsed.port
   return parsed.hostname in self.hosts and (port is None or 1<=port<=65535)
  except ValueError:return False
 def allow(self,ip,kind):
  capacity,rate=(30,1) if kind=='POST' else (120,10);key=(ip,kind);now=self.clock()
  with self.lock:
   tokens,stamp=self.buckets.pop(key,(capacity,now));tokens=min(capacity,tokens+max(0,now-stamp)*rate);allowed=tokens>=1
   self.buckets[key]=(tokens-1 if allowed else tokens,now)
   while len(self.buckets)>2048:self.buckets.popitem(last=False)
   return allowed
