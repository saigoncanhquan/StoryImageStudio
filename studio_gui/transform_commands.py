from copy import deepcopy

DEFAULTS = dict(dx=0, dy=0, scale=1, mirror=False, order=0)


def transformed(layout, key, changes):
    group, name = key
    result = deepcopy(layout)
    items = result.setdefault(group, {})
    current = items.get(name, {})
    values = {} if changes is None else current | changes
    for field, low, high in (("dx",-1,1), ("dy",-1,1), ("scale",.25,2), ("order",-10,10)):
        if field in values:
            values[field] = round(max(low, min(high, values[field])), 6)
    values = {k:v for k,v in values.items() if v != DEFAULTS.get(k)}
    if values:
        items[name] = values
    else:
        items.pop(name, None)
        if not items:
            result.pop(group)
    return result
