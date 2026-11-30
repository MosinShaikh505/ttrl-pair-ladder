"""Verify an exported CSV's SHA-256 linkage. This does not prove external provenance."""
import csv,hashlib,sys

def verify(path):
 previous='0'*64;count=0
 with open(path,newline='',encoding='utf-8') as source:
  for row in csv.DictReader(source):
   digest=hashlib.sha256((previous+'|'+row['kind']+'|'+row['payload_json']).encode()).hexdigest()
   if row['previous_sha256']!=previous or row['sha256']!=digest:raise ValueError('Chain mismatch at sequence '+row['sequence'])
   previous=digest;count+=1
 return count,previous
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('Usage: python3 scripts/verify_journal.py journal.csv')
 try:
  count,head=verify(sys.argv[1]);print(f'VALID: {count} entries; head {head}')
 except (OSError,ValueError,KeyError) as e:raise SystemExit(f'INVALID: {e}')
