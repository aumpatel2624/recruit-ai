"""Turn a table of canonical names and other wordings into a lookup."""


def _lookup(table):
    return {alias.casefold(): name
            for name, others in table.items()
            for alias in (name, *others.split("|")) if alias}
