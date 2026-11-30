// Some sandbox kernels deny interface enumeration. Vite only uses this for its
// informational startup URLs; retain normal behavior on ordinary hosts.
import os from 'node:os';
const original=os.networkInterfaces;
os.networkInterfaces=function(){try{return original()}catch{return {lo:[{address:'127.0.0.1',netmask:'255.0.0.0',family:'IPv4',mac:'00:00:00:00:00:00',internal:true,cidr:'127.0.0.1/8'}]}}};
