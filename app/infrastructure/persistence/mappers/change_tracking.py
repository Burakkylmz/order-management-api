def assign_changes(model: object, values: dict[str, object]) -> bool:
    """Set the attributes whose value differs. Return whether anything changed.

    Only real changes are written, so a no-op update leaves ``updated_at`` alone.
    """
    changed = False
    for name, value in values.items():
        if getattr(model, name) != value:
            setattr(model, name, value)
            changed = True
    return changed
