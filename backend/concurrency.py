"""Small bounded batches for independent public reads; no nested shared-pool deadlocks."""
from concurrent.futures import ThreadPoolExecutor

def parallel_reads(function,items,max_workers=3):
    items=list(items)
    if not items:return []
    workers=min(len(items),max_workers,3)
    if workers<1:raise ValueError('At least one worker required')
    # A scoped pool joins every in-flight read before returning, including failures.
    # Each provider call has its own network timeout. Nothing is published partially.
    with ThreadPoolExecutor(max_workers=workers,thread_name_prefix='ttrl-read') as pool:
        futures=[pool.submit(function,item) for item in items]
        return [future.result() for future in futures]
