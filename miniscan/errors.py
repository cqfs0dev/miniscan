# miniscan/errors.py
# Exceptions du projet (voir module 16).

class MiniscanError(Exception):
    pass

class TargetError(MiniscanError):
    pass

class ResolveError(MiniscanError):
    pass
