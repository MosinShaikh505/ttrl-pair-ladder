"""Rebuild synthetic balances from all journal fills and settlements.

This detects state-only corruption. Local writers can still rewrite both the
journal and state; independently signed/off-host checkpoints remain necessary.
"""
from decimal import Decimal

INITIAL = Decimal('10000.000000')
ZERO = Decimal(0)


def number(value):
    if isinstance(value, bool):
        raise ValueError('Invalid ledger amount')
    result = Decimal(str(value))
    if not result.is_finite() or result < 0:
        raise ValueError('Invalid ledger amount')
    return result


def reconcile(state, events):
    cash, fees, realized = INITIAL, ZERO, ZERO
    positions, fills, settlements, ids = {}, [], [], set()
    for kind, payload in events:
        if kind not in ('FILL', 'SETTLE'):
            continue
        market, asset, tick = payload['market'], payload['asset'], payload['tick']
        if asset not in ('BTC', 'ETH') or type(tick) is not int or not 0 <= tick <= state['tick']:
            raise ValueError('Invalid ledger market/tick')
        if not isinstance(market, str) or not market.startswith(asset + '-SYN-'):
            raise ValueError('Invalid ledger market')
        if kind == 'FILL':
            side, qty = payload['side'], payload['qty']
            if side not in ('UP', 'DOWN') or type(qty) is not int or qty <= 0:
                raise ValueError('Invalid ledger fill')
            if payload['id'] in ids:
                raise ValueError('Duplicate ledger fill')
            ids.add(payload['id'])
            cost, charge = number(payload['cost']), number(payload['fee'])
            if cost <= charge or sum(x['qty'] for x in payload['levels']) != qty:
                raise ValueError('Invalid ledger fill totals')
            if sum((number(x['cost']) + number(x['fee']) for x in payload['levels']), ZERO) != cost:
                raise ValueError('Ledger level cost mismatch')
            if sum((number(x['fee']) for x in payload['levels']), ZERO) != charge:
                raise ValueError('Ledger level fee mismatch')
            p = positions.setdefault(market, dict(asset=asset, UP=0, DOWN=0,
                up_cost='0', down_cost='0', first_tick=tick))
            p[side] += qty
            field = 'up_cost' if side == 'UP' else 'down_cost'
            p[field] = str(number(p[field]) + cost)
            cash -= cost
            fees += charge
            fills.append({k: v for k, v in payload.items() if k != 'reason'})
            if cash < 0:
                raise ValueError('Ledger cash below zero')
        else:
            p = positions.pop(market, None)
            winner = payload['winner']
            if p is None or winner not in ('UP', 'DOWN'):
                raise ValueError('Settlement without valid inventory')
            payout = number(payload['payout'])
            cost = number(p['up_cost']) + number(p['down_cost'])
            pnl = Decimal(str(payload['pnl']))
            if (payout != p[winner] or number(payload['cost']) != cost or pnl != payout - cost
                    or payload['UP'] != p['UP'] or payload['DOWN'] != p['DOWN']
                    or payload['paired'] != min(p['UP'], p['DOWN'])):
                raise ValueError('Ledger settlement mismatch')
            cash += payout
            realized += pnl
            settlements.append({k: v for k, v in payload.items() if k != 'reason'})
    for field, expected in [('initial', INITIAL), ('cash', cash), ('fees', fees), ('realized', realized)]:
        if Decimal(str(state[field])) != expected:
            raise ValueError('Ledger/state mismatch: ' + field)
    actual = state['positions']
    if set(actual) != set(positions):
        raise ValueError('Ledger/state inventory mismatch')
    for market, p in positions.items():
        a = actual[market]
        for field in ('asset', 'UP', 'DOWN', 'first_tick'):
            if type(a[field]) is not type(p[field]) or a[field] != p[field]:
                raise ValueError('Ledger/state position mismatch: ' + field)
        for field in ('up_cost', 'down_cost'):
            if number(a[field]) != number(p[field]):
                raise ValueError('Ledger/state position cost mismatch')
    if (state['fill_count'] != len(fills) or state['fills'] != fills[-500:]
            or state['settlements'] != settlements):
        raise ValueError('Ledger/state history mismatch')
    return dict(valid=True, fills=len(fills), settlements=len(settlements),
                cash=str(cash), scope='Synthetic journal-to-state accounting; not external attestation')
