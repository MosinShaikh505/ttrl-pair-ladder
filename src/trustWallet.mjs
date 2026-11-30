// Strictly read-only EIP-1193 client. No signing, transaction or chain-switch methods.
export const READ_METHODS=Object.freeze(['eth_requestAccounts','eth_accounts','eth_chainId','eth_blockNumber','eth_getBlockByNumber','eth_getBalance']);
const allowed=new Set(READ_METHODS);
export function trustProvider(surface){
 const candidates=[surface?.trustwallet?.ethereum,surface?.trustwallet,surface?.ethereum,...(Array.isArray(surface?.ethereum?.providers)?surface.ethereum.providers:[])];
 return candidates.find(p=>p&&typeof p.request==='function'&&(p.isTrust===true||p.isTrustWallet===true))||null;
}
function quantity(v){if(typeof v!=='string'||(v.length>66||!/^0x[0-9a-f]+$/i.test(v)))throw Error('Invalid wallet quantity');return BigInt(v)}
function check(signal){if(signal?.aborted)throw Error('Wallet read cancelled')}
export async function readRequest(provider,method,params,signal){
 check(signal);if(!allowed.has(method))throw Error('Wallet method is disabled');
 const value=await provider.request({method,...(params?{params}:{})});check(signal);return value;
}
export function nativeUnits(wei){const n=BigInt(wei),scale=10n**18n;return `${n/scale}.${String(n%scale).padStart(18,'0')}`}
export async function readTrustWallet(provider,expected,authorize,signal){
 if(!provider||(provider.isTrust!==true&&provider.isTrustWallet!==true))throw Error('Trust Wallet injected provider was not found');
 if(!/^0x[0-9a-f]{40}$/i.test(expected.address)||![1,56].includes(expected.chain_id))throw Error('Unsupported wallet binding');
 await authorize(expected);check(signal);
 const accounts=await readRequest(provider,'eth_requestAccounts',undefined,signal);
 const address=expected.address.toLowerCase();
 if(!Array.isArray(accounts)||!accounts.some(a=>typeof a==='string'&&a.toLowerCase()===address))throw Error('Selected account is not the founder-approved address');
 const chain=Number(quantity(await readRequest(provider,'eth_chainId',undefined,signal)));
 if(chain!==expected.chain_id)throw Error('Choose the approved network in Trust Wallet; automatic network switching is disabled');
 const block=await readRequest(provider,'eth_blockNumber',undefined,signal);quantity(block);
 const details=await readRequest(provider,'eth_getBlockByNumber',[block,false],signal);
 if(!details||details.number?.toLowerCase()!==block.toLowerCase())throw Error('Wallet returned a mismatched block');
 const timestamp=Number(quantity(details.timestamp));
 if(!Number.isSafeInteger(timestamp)||!(-15<=Date.now()/1000-timestamp&&Date.now()/1000-timestamp<=90))throw Error('Wallet block is stale or future-dated');
 const raw=await readRequest(provider,'eth_getBalance',[address,block],signal),wei=quantity(raw);
 const finalAccounts=await readRequest(provider,'eth_accounts',undefined,signal),finalChain=Number(quantity(await readRequest(provider,'eth_chainId',undefined,signal)));
 if(finalChain!==chain||!Array.isArray(finalAccounts)||!finalAccounts.some(a=>typeof a==='string'&&a.toLowerCase()===address))throw Error('Account/network changed during wallet read');
 await authorize(expected);check(signal);
 return {address,chain_id:chain,symbol:chain===56?'BNB':'ETH',balance_wei:wei.toString(),balance:nativeUnits(wei),block_number:BigInt(block).toString(),source_ts:timestamp,read_at:Date.now()/1000,source:'TRUST WALLET INJECTED PROVIDER',server_verified:false,ownership_verified:false};
}
