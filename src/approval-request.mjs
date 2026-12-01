// Requests are unsigned review documents. They never authorize a server action.
export const REQUEST_SCOPES = Object.freeze(['polymarket.read','polymarket.stream','research.rotate','research.paper','research.strategy','research.replay','research.raw','research.evaluate','binance.candles','binance.universe','binance.read','spot.read','wallet.read']);
export function approvalRequest(principal, digest, hours, scopes, now=Date.now()) {
 if (!principal || principal.mode!=='RESEARCH_READ_ONLY' || !/^[a-f0-9]{64}$/.test(digest||'')) throw Error('Verified research approval and code digest required');
 if (!Number.isInteger(hours)||hours<1||hours>24) throw Error('Request lifetime must be 1–24 hours');
 if (!Array.isArray(scopes)||!scopes.length||new Set(scopes).size!==scopes.length||scopes.some(s=>!REQUEST_SCOPES.includes(s)||!principal.scopes.includes(s))) throw Error('Select only currently approved research scopes');
 if (!Number.isFinite(now)||principal.expires_at*1000<=now) throw Error('Approval expired: verify a renewed grant before exporting');
 const text=v=>{if(typeof v!=='string'||!v||v.length>256)throw Error('Invalid approval identity');return v};
 return {schema:1,kind:'UNSIGNED_RESEARCH_RENEWAL_REQUEST',authorizes_access:false,created_at:new Date(now).toISOString(),audience:'ttrl-pair-ladder',mode:'RESEARCH_READ_ONLY',account_id:text(principal.account_id),device_id:text(principal.device_id),previous_grant_id:text(principal.grant_id),strategy_digest:digest,requested_hours:hours,scopes:[...scopes].sort(),markets:principal.markets.map(text),symbols:(principal.symbols||[]).map(text),wallets:scopes.includes('wallet.read')?(principal.wallets||[]).map(w=>({address:text(w.address),chain_id:w.chain_id})):[],review:'Untrusted request only. Founder must independently verify identity, exact resources, code digest and lifetime before offline signing. No private key or bearer credential is included.'};
}
