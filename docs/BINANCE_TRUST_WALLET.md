# Binance and Trust Wallet integration

The owner's “Trust” request is interpreted as Trust Wallet. This checkpoint adds read-only capabilities; it does not connect an actual account, accept exchange secrets, sign a message or transfer funds.

## Binance public comparison data

`backend/exchanges.py` reads the most recent aggregate trade for BTCUSDT, ETHUSDT and BNBUSDT from Binance's fixed public GET `/api/v3/aggTrades` endpoint. Each result includes its source trade timestamp, receive time and explicit USDT quote currency. It is neither a Binance account balance nor a prediction-market executable order book.

Founder grants need the additional `binance.read` scope. Existing demo credentials or a `spot.read` grant alone are insufficient. The continuous observer can include Binance in its 5-second observation cycle; it still requires a valid Polymarket snapshot for a combined observation. An independent READ BINANCE SNAPSHOT action calls the same permission-gated reader without depending on Polymarket connectivity.

Prices must be finite and positive, with source timestamps no older than 15 seconds and no more than 2 seconds in the future. Empty/invalid/stale responses are not published. Access/rate/region denial codes 401, 403, 418, 429 and 451 disable automatic Binance retries for that observation until an authorized restart. No proxy, alternate hostname or access bypass is provided.

USDT is not assumed equal to USD. These quotes do not determine Polymarket settlement, do not enter synthetic equity, and do not trigger Binance trades. Trading, withdrawals and authenticated Binance account APIs are not implemented.

## Trust Wallet read-only provider

The client detects a Trust Wallet EIP-1193 injected provider using its self-reported `isTrust`/`isTrustWallet` flags, including the multi-provider array. The user explicitly clicks CONNECT / READ BALANCE. There is no automatic wallet connection.

Supported chains: Ethereum mainnet (1, native ETH) and BNB Smart Chain (56, native BNB). ERC-20/BEP-20 token balances, Bitcoin/Solana accounts, QR WalletConnect pairing, native app links and token approvals are not implemented.

A founder grant must include `wallet.read` and exact address/chain bindings. POST `/api/wallet/authorize` checks the client credential, founder signature, expiry/revocation/code digest and selected binding before any wallet account request and again before a result is displayed. It returns authorization metadata only: it is not a generic RPC relay and never receives a private key or seed phrase.

The client allowlist is limited to:

- `eth_requestAccounts`
- `eth_accounts`
- `eth_chainId`
- `eth_blockNumber`
- `eth_getBlockByNumber`
- `eth_getBalance`

There are no signing, send-transaction, contract-approval, chain-switch or add-network calls. A wrong account/network rejects; the user chooses the network in the wallet itself. A balance is read at a selected block number; account/network are checked again afterward. Provider change/disconnect events clear the displayed snapshot and abort further reads. Block timestamps are checked for obvious stale/future data.

The returned balance is explicitly **provider-reported**, not a server-verified blockchain balance or cryptographic ownership proof. Provider flags can be spoofed by an injected provider. Browser/wallet compromise is outside the assurance provided by this module. No balance is imported into the paper ledger. App-side clearing does not revoke a connected site's permissions inside Trust Wallet.

## Founder grant example

Run on the founder-controlled signing machine with external secure paths. `PUBLIC_EVM_ADDRESS` must be replaced by the intended public address; no sample below contains an actual owner credential.

```sh
python3 scripts/founder_authority.py grant --trust /secure/ttrl/trust.json --private-key /secure/ttrl/founder.pem --account OWNER_ACCOUNT --device REGISTERED_DEVICE --market EXACT_APPROVED_SLUG --spot --binance --wallet 56:PUBLIC_EVM_ADDRESS --hours 1 --out /secure/ttrl/research.grant
```

Use `--wallet 1:PUBLIC_EVM_ADDRESS` for ETH; repeat `--wallet` for separately approved address/network pairs. The backend digest now includes the exchange and wallet authorization modules, so earlier grants require renewal after this code update.

## Validation and limits

100 Python tests and 12 pure-JavaScript wallet-adapter tests passed locally; production frontend build passed. These tests use generated ephemeral grant keys, mocked data providers and a mocked wallet. No real Trust Wallet or Binance account was connected. Browser visual QA, physical-wallet tests and end-to-end external connectivity remain unverified. CI/GitHub Actions were not run.

Official references inspected:

- https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints
- https://github.com/trustwallet/tw-agent-skills/blob/main/skills/sdk/references/trust-developer.md
- https://ethereum.org/developers/docs/apis/json-rpc/
