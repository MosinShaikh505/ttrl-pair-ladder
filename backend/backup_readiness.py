"""Read-only freshness assessment after caller verifies exact signed checkpoint bytes."""
import math
from .access import canonical
import hashlib

def assess(claims, verification, rehearsal=None, now=None, max_backup_hours=24, max_rehearsal_hours=24):
    if isinstance(now,bool) or not isinstance(now,(int,float)) or not math.isfinite(now):raise ValueError('Finite current time required')
    for hours in (max_backup_hours,max_rehearsal_hours):
        if type(hours) is not int or not 1<=hours<=8760:raise ValueError('Policy hours must be 1..8760')
    if verification.get('valid') is not True or verification.get('latest_digest_pinned') is not True:raise ValueError('Verified independently pinned checkpoint required')
    if claims.get('archive_sha256')!=verification.get('archive_sha256') or claims.get('sequence')!=verification.get('sequence'):raise ValueError('Checkpoint proof binding mismatch')
    created=claims.get('created_at')
    if type(created) is not int:raise ValueError('Invalid signed checkpoint time')
    age=now-created;reasons=[]
    if age < -30:reasons.append('CHECKPOINT_CLOCK_FUTURE')
    if age>max_backup_hours*3600:reasons.append('BACKUP_TOO_OLD')
    local_match=False;rehearsal_age=None
    if not isinstance(rehearsal,dict):reasons.append('REHEARSAL_MISSING')
    else:
        required=dict(kind='ISOLATED_SIGNED_RECOVERY_REHEARSAL',passed=True,
            archive_sha256=verification['archive_sha256'],checkpoint_sha256=verification['checkpoint_sha256'],
            owner_key_sha256=claims['owner_key_sha256'],sequence=claims['sequence'],
            latest_checkpoint_pinned=True,account_state_preserved=True,journals_preserved=True,
            resumed_strategy=False,production_database_opened=False,restored_copy_retained=False)
        local_match=all(type(rehearsal.get(k)) is type(v) and rehearsal[k]==v for k,v in required.items())
        ended=rehearsal.get('completed_at_unix')
        if not local_match:reasons.append('REHEARSAL_BINDING_MISMATCH')
        elif type(ended) not in (int,float) or not math.isfinite(ended):reasons.append('REHEARSAL_TIME_MISSING')
        else:
            rehearsal_age=now-ended
            if rehearsal_age < -30 or ended<created:reasons.append('REHEARSAL_CLOCK_INVALID')
            elif rehearsal_age>max_rehearsal_hours*3600:reasons.append('REHEARSAL_TOO_OLD')
    return dict(schema=1,kind='BACKUP_READINESS',status='ACTION_REQUIRED' if reasons else 'LOCAL_CHECKS_PASS',
        reasons=reasons,checkpoint_age_seconds=round(age,3),rehearsal_age_seconds=round(rehearsal_age,3) if rehearsal_age is not None else None,
        archive_sha256=verification['archive_sha256'],checkpoint_sha256=verification['checkpoint_sha256'],
        sequence=claims['sequence'],latest_checkpoint_pinned=True,
        policy=dict(max_backup_hours=max_backup_hours,max_rehearsal_hours=max_rehearsal_hours),
        rehearsal_report_sha256=hashlib.sha256(canonical(rehearsal)).hexdigest() if isinstance(rehearsal,dict) else None,
        rehearsal_evidence='Unsigned local report: forgeable by a local administrator; not independent attestation',
        production_ready=False,off_host_durability_verified=False,real_orders_sent=0)
