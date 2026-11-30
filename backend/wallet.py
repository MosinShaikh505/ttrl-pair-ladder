"""Authorize wallet read scope only. No RPC relay, balances, keys or signing routes."""
import re
from .access import AccessDenied
CHAINS={1:dict(name='Ethereum',symbol='ETH',decimals=18),56:dict(name='BNB Smart Chain',symbol='BNB',decimals=18)}
def normalize_wallet(address,chain_id):
    if not isinstance(address,str) or not re.fullmatch(r'0x[0-9a-fA-F]{40}',address):raise ValueError('A 20-byte EVM public address is required')
    if type(chain_id) is not int or chain_id not in CHAINS:raise ValueError('Only Ethereum (1) and BNB Smart Chain (56) native balance reads are supported')
    return dict(address=address.lower(),chain_id=chain_id)
def authorize_wallet(policy,client_key,permit,address,chain_id):
    wallet=normalize_wallet(address,chain_id)
    principal=policy.authorize(client_key,permit,'wallet.read',wallet_address=wallet['address'],chain_id=wallet['chain_id'])
    return dict(ok=True,mode='WALLET_READ_ONLY',wallet=wallet,network=CHAINS[chain_id],principal=principal,
        ownership_verified=False,balance_source='USER WALLET PROVIDER — NOT SERVER-VERIFIED',signing=False,transactions=False)
