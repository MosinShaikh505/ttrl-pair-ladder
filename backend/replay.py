"""Bounded, authorized replay of sampled observations; no execution or network I/O."""
import hashlib,json,math
from .access import canonical,strict_json

MAX_ROWS=200
MAX_PAYLOAD=2*1024*1024

def replay(engine,policy,client_key,permit,slug,after=0,through=None,limit=100):
    if not isinstance(slug,str) or not 3<=len(slug)<=160 or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in slug):raise ValueError('Exact market slug required')
    if type(after) is not int or not 0<=after<=9223372036854775807 or type(limit) is not int or not 1<=limit<=MAX_ROWS:raise ValueError('Invalid replay cursor or page size')
    if through is not None and (type(through) is not int or not after<=through<=9223372036854775807):raise ValueError('Invalid replay upper boundary')
    def authorize():
        policy.authorize(client_key,permit,'polymarket.read',slug)
        return policy.authorize(client_key,permit,'research.replay',slug)
    principal=authorize()
    where="account_id=? AND device_id=? AND CASE WHEN json_valid(payload) THEN json_extract(payload,'$.market.market.slug') END=?"
    args=(principal['account_id'],principal['device_id'],slug)
    with engine.lock:
        maximum=engine.db.execute('SELECT COALESCE(MAX(id),0) FROM research_observations WHERE '+where,args).fetchone()[0]
        upper=maximum if through is None else min(through,maximum)
        rows=list(engine.db.execute('SELECT id,received_at,payload FROM research_observations WHERE '+where+' AND id>? AND id<=? ORDER BY id LIMIT ?',args+(after,upper,limit+1)))
    frames=[];previous='0'*64
    for row in rows[:limit]:
        if len(row['payload'].encode())>MAX_PAYLOAD:raise ValueError('Replay observation too large')
        payload=strict_json(row['payload']);received=float(row['received_at'])
        if not math.isfinite(received):raise ValueError('Invalid replay receive timestamp')
        live=payload.get('market',{});market=live.get('market',{})
        if market.get('slug')!=slug:raise ValueError('Replay market mismatch')
        # Explicit projections prevent database additions from becoming accidental data disclosures.
        metadata={k:market[k] for k in ('id','slug','question','outcomes','tokens','resolution_source','start','end') if k in market}
        books={}
        for outcome,b in live.get('books',{}).items():
            if not isinstance(outcome,str) or not isinstance(b,dict):raise ValueError('Malformed replay book')
            books[outcome]={k:b[k] for k in ('bids','asks','timestamp','token') if k in b}
        frame=dict(observation_id=row['id'],received_at=received,market=metadata,books=books,transport=payload.get('transport','polling'),historical=True,execution='DISABLED',previous_sha256=previous)
        if 'spot.read' in principal['scopes']:
            frame['reference_spot']={a:{k:v[k] for k in ('product','price','source','source_ts','received_at','settlement_oracle') if k in v} for a,v in payload.get('reference_spot',{}).items()}
        if 'binance.read' in principal['scopes']:
            frame['binance']={a:{k:v[k] for k in ('product','price','source','source_ts','received_at','settlement_oracle') if k in v} for a,v in payload.get('binance',{}).items()}
        frame['sha256']=hashlib.sha256(canonical(frame)).hexdigest();previous=frame['sha256'];frames.append(frame)
    authorize()  # Revocation during a database read must deny the entire response.
    result=dict(schema=1,provenance='SAMPLED HISTORICAL RESEARCH · NOT LIVE',market_slug=slug,execution='DISABLED',through_id=upper,after_id=after,next_after_id=frames[-1]['observation_id'] if frames else after,has_more=len(rows)>limit,frames=frames,page_sha256=previous,integrity='Unsigned page checksum; not an independently anchored tamper proof')
    return result
