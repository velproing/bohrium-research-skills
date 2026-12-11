"""Small, source-preserving extension for coordinated mechanistic statements.

This is a grammar helper, not scientific entailment. It never invents an edge;
it checks a proposed edge against separately named clauses of the quoted source.
"""
import re


def compound_relation(statement, source, target, zones, nodes):
    # Import here because relation_evidence calls this only after basic matching.
    from relation_evidence import explicit_relation, scoped_statement, names_of, noun, PREDICATES, UNRESOLVED_LANGUAGE
    # Do not lift an affirmative-looking tail out of a negated, hypothetical or
    # uncertain coordinated statement. Such scope needs actual source review.
    if UNRESOLVED_LANGUAGE.search(statement):
        return None
    statement, global_setting = scoped_statement(statement)
    names = set().union(*(names_of(n) for n in nodes.values()))
    subject = noun(names)
    verbs = '|'.join('(?:'+p[0]+')' for p in PREDICATES.values())
    # Only split conjunctions when the next clause has a named subject and a
    # known predicate; named object lists remain intact for explicit_relation.
    boundary = r'\s*(?:;|；|,?\s+(?:and|whereas|while|but)\s+)\s*(?='+subject+r'\s+(?:(?:is|was|are|were)\s+)?(?:'+verbs+r'))'
    clauses = re.split(boundary, statement, flags=re.I)
    candidates = []
    for clause in clauses:
        clause = clause.strip()
        main, setting = scoped_statement(clause)
        setting = setting or global_setting
        hits = explicit_relation(main, source, target, zones, nodes)
        if hits:
            candidates.extend((hit, setting, clause, 'named_clause') for hit in hits)
            continue
        # Shared-subject coordination: A activates B and recruits C. Do not
        # propagate the subject through a second named-subject clause.
        match = re.fullmatch('('+subject+r')\s+(.+)', main, re.I)
        if match:
            parts = re.split(r'\s+and\s+(?=(?:'+verbs+r')\s+)', match[2], flags=re.I)
            if len(parts)>1:
                for part in parts:
                    derived = match[1]+' '+part
                    candidates.extend((hit, setting, clause, 'shared_named_subject')
                                      for hit in explicit_relation(derived, source, target, zones, nodes))
    signatures = {(hit, setting) for hit,setting,_,_ in candidates}
    if len(signatures)!=1:
        return None
    hit, setting, clause, mode = candidates[0]
    return {'hit':hit,'condition':setting,'source_clause':clause,'clause_mode':mode}
