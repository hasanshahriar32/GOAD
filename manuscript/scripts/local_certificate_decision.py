"""Per-use comparator for successful, order-eligible certificate authentications."""


def local_decision(strong, compatible, conflict=False):
    if not set(strong) <= set(compatible):
        raise ValueError('Strong certificate matches must also be compatible')
    if conflict:
        return 'conflicting_evidence', None, sorted(compatible)
    possible = sorted(strong or compatible)
    if len(possible) == 1:
        basis = 'strong_match' if strong else 'singleton_by_exclusion'
        return basis, possible[0], possible
    return ('ambiguous' if possible else 'no_consistent_candidate'), None, possible
