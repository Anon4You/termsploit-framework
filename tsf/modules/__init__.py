"""Module loader. Importing each group registers its modules."""

_LOADED = False


def load_all():
    global _LOADED
    if _LOADED:
        return
    from . import analyze, brute, crypto, ddos, gather, obfuscate, osint, scanner  # noqa: F401

    _LOADED = True
