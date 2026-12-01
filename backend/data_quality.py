"""Bounded, deterministic binary-book safety diagnostics; no network or trading."""
import math
from decimal import Decimal, InvalidOperation

MAX_AGE=15
MAX_FUTURE=2
MAX_PAIR_SKEW=3

def assess(live, now):
    issues=[];ages={};timestamps=[]
    if not isinstance(live,dict):live={}
    market=live.get('market') or {};books=live.get('books') or {}
    if not isinstance(market,dict):market={}
    outcomes=market.get('outcomes',[]);tokens=market.get('tokens',[])
    if not isinstance(outcomes,list) or not isinstance(tokens,list) or len(outcomes)!=2 or len(tokens)!=2 or any(not isinstance(x,str) or not x for x in outcomes+tokens) or len(set(outcomes))!=2 or len(set(tokens))!=2:
        issues.append('INVALID_BINARY_MAPPING');outcomes=[]
    for outcome,token in zip(outcomes,tokens):
        book=books.get(outcome,{}) if isinstance(books,dict) else {}
        if not isinstance(book,dict):book={}
        if book.get('token')!=token:issues.append('TOKEN_MISMATCH')
        try:
            stamp=book['timestamp']
            if isinstance(stamp,bool):raise ValueError()
            stamp=float(stamp)
            if not math.isfinite(stamp):raise ValueError()
            age=now-stamp
            ages[outcome]=round(age,3);timestamps.append(stamp)
            if age>MAX_AGE:issues.append('STALE_BOOK')
            if age < -MAX_FUTURE:issues.append('FUTURE_CLOCK_SKEW')
        except (KeyError,TypeError,ValueError,OverflowError):issues.append('INVALID_TIMESTAMP')
        try:
            bid=Decimal(str(book['bids'][0][0]));ask=Decimal(str(book['asks'][0][0]))
            if not bid.is_finite() or not ask.is_finite() or not 0<bid<ask<1:raise ValueError()
        except (KeyError,TypeError,IndexError,ValueError,InvalidOperation):issues.append('INVALID_OR_CROSSED_BOOK')
    skew=max(timestamps)-min(timestamps) if len(timestamps)==2 else None
    if skew is not None and skew>MAX_PAIR_SKEW:issues.append('ASYNC_PAIR_SKEW')
    return dict(status='BLOCKED' if issues else 'PASS',safe_for_snapshot_paper=not issues,
        reasons=sorted(set(issues)),book_age_seconds=ages,pair_skew_seconds=round(skew,3) if skew is not None else None,
        limits=dict(max_age_seconds=MAX_AGE,max_future_seconds=MAX_FUTURE,max_pair_skew_seconds=MAX_PAIR_SKEW),
        scope='Current binary quote snapshot only; market lifecycle, depth and permissions are checked separately',
        sequence_gap_detection='Unavailable for HTTP snapshots; stream transport performs its own resynchronization',execution='DISABLED')
