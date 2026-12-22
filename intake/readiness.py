"""Evidence available before a forecast. Never score credit or expose reference balances."""
from database import store
from finance import engine


FINANCIAL = frozenset({'sao_ke', 'bctc'})
PRESENT = frozenset({'co_san', 'checked'})


def needs_intake(case):
    """Identify declarations that require review once intake is started.

    A new sample attachment cannot lift the requirement for a reviewed declaration.
    Portfolio-only records have no intake channel. Flag their missing evidence
    separately and retain the existing, read-only baseline analysis.
    """
    if case not in engine.CASES:
        return True
    return case in engine.ALIASES and not any(d['ma_ho_so'] in FINANCIAL and d['trang_thai'] in PRESENT
                   for d in engine.DOCS.get(case, ()))


def locked(case, state):
    if case not in engine.CASES:
        return True
    form = state.get('intake') or {}
    # A missing document is evidence to investigate, not an intake in progress.
    # A customer who opted into a declaration must complete its review first.
    hold = state.get('intakeHold') or (bool(form) and needs_intake(case))
    return bool(hold and form.get('status') != 'reviewed')


def inspect(case, state):
    if not state.get('consent') or case not in engine.CASES:
        return None
    docs = store.documents(case, state)
    form = state.get('intake') or {}
    facts = form.get('facts', {})
    held = locked(case, state)
    portal = case in engine.ALIASES
    missing = [d['code'] for d in docs if d['state'] in ('thieu','requested')]
    pending = [d['code'] for d in docs if d['state']=='received']
    verified = sum(d['state'] in PRESENT for d in docs)
    absent = sorted(FINANCIAL - {d['code'] for d in docs})
    if held:
        route = 'intake'
    else:
        route = 'incomplete' if verified < len(docs) or absent else 'available'
    checks = []
    if pending:
        checks.append('check_received')
    if missing or absent:
        checks.append('documents')
    if 'sao_ke' in missing + absent:
        checks.append('cash_evidence')
    if 'bctc' in missing + absent:
        checks.append('sales_evidence')
    if 'incoming' in facts and 'payday' not in facts:
        checks.append('collection_date')
    if held or facts:
        if not {'bill','cash','due'} <= facts.keys():
            checks.append('bill')
        checks.append('repayment')
    checks.append('review' if held else 'forecast')
    return dict(route=route, locked=held, portal=portal, phase=form.get('status','idle'),
                available=verified, total=len(docs), missing=missing, pending=pending,
                absent=absent, checks=checks, declared=sorted({'bill','cash','due','incoming','payday','need'} & facts.keys()))
