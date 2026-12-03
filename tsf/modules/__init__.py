"""Module loader. Importing each group registers its modules."""

_LOADED = False


def load_all():
    global _LOADED
    if _LOADED:
        return
    from . import brute, ddos, osint, crypto, scam, scanner, payload, util, obfuscate  # noqa: F401

    _LOADED = True
