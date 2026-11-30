import React,{useEffect,useRef,useState} from 'react';
import {trustProvider,readTrustWallet} from './trustWallet.mjs';
export function TrustWalletPanel({headers,principal}){
 const [choice,setChoice]=useState(''),[result,setResult]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[available,setAvailable]=useState(false);const controller=useRef(null);
 const approved=(principal.wallets||[]).filter(w=>w&&typeof w.address==='string'&&[1,56].includes(w.chain_id));
 useEffect(()=>{const provider=trustProvider(window);setAvailable(!!provider);
  const invalidate=()=>{controller.current?.abort();setResult(null);setError('Wallet account/network changed. Reconnect to refresh.')};
  provider?.on?.('accountsChanged',invalidate);provider?.on?.('chainChanged',invalidate);provider?.on?.('disconnect',invalidate);
  return()=>{controller.current?.abort();provider?.removeListener?.('accountsChanged',invalidate);provider?.removeListener?.('chainChanged',invalidate);provider?.removeListener?.('disconnect',invalidate)};
 },[]);
 async function authorize(wallet){const r=await fetch('/api/wallet/authorize',{method:'POST',headers:headers(),body:JSON.stringify(wallet),signal:controller.current?.signal});const x=await r.json();if(!r.ok)throw Error(x.error||'Wallet permission denied');return x}
 async function connect(){if(busy)return;setBusy(true);setError('');setResult(null);controller.current?.abort();const request=new AbortController();controller.current=request;
  try{const wallet=approved.find(w=>`${w.chain_id}:${w.address}`===choice);if(!wallet)throw Error('Select a founder-approved address');const next=await readTrustWallet(trustProvider(window),wallet,authorize,request.signal);if(!request.signal.aborted)setResult(next)}catch(e){if(!request.signal.aborted)setError(e.message)}finally{if(controller.current===request)setBusy(false)}
 }
 function disconnect(){controller.current?.abort();setResult(null);setBusy(false);setError('');}
 return <div className="source-card"><b>TRUST WALLET · READ ONLY</b><p>Public account and native ETH/BNB balance only. No seed phrase, private key, signing, token approval, transaction or funds transfer is requested.</p>
 {!principal.scopes.includes('wallet.read')||!approved.length?<p className="yellow">Locked: a new founder grant with wallet.read and exact address/network bindings is required.</p>:<><label>APPROVED PUBLIC ADDRESS<select value={choice} disabled={busy} onChange={e=>{setChoice(e.target.value);setResult(null)}}><option value="">Select approved wallet</option>{approved.map(w=><option key={`${w.chain_id}:${w.address}`} value={`${w.chain_id}:${w.address}`}>{w.chain_id===56?'BNB':'ETH'} · {w.address}</option>)}</select></label><p>{available?'Trust Wallet provider detected (self-reported identifier).':'Install/use the Trust Wallet extension or its dApp browser. WalletConnect QR pairing is not implemented.'}</p><button type="button" disabled={busy||!available||!choice} onClick={connect}>{busy?'READING WALLET…':'CONNECT / READ BALANCE'}</button><button type="button" onClick={disconnect}>CLEAR CONNECTION</button></>}
 {result&&<><p>{result.address} · {result.chain_id===56?'BNB Smart Chain':'Ethereum'}</p><p className="green">{result.balance} {result.symbol}</p><p>Block {result.block_number} · {new Date(result.source_ts*1000).toISOString()}</p><p className="yellow">Provider-reported snapshot; not ownership proof or a server-verified balance. Refresh manually. This value never enters paper equity.</p></>}{error&&<p className="red" role="alert">{error}</p>}<p>Clearing this panel does not revoke permissions in your wallet. Manage connected sites in Trust Wallet itself.</p></div>
}
