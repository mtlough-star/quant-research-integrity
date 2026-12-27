"""Strict JSON and narrowly typed primitives."""
import hashlib
import json
import math
import os
import re
import stat
from datetime import datetime, timezone
from pathlib import Path
from .result import InvalidInput

def _pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise InvalidInput("DUPLICATE_JSON_KEY")
        out[key] = value
    return out

def _constant(_):
    raise InvalidInput("NONFINITE_NUMBER")

MAX_METADATA_BYTES = 16 * 1024 * 1024

def _metadata_identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns,
            st.st_ctime_ns, st.st_nlink)

def load_json(path):
    """Read bounded local regular metadata; never open a declared FIFO for reading."""
    try:
        if not all(hasattr(os, k) for k in ("O_NOFOLLOW", "O_NONBLOCK")):
            raise InvalidInput("SAFE_METADATA_READ_UNSUPPORTED")
        p = Path(path)
        before = p.lstat()
        if not stat.S_ISREG(before.st_mode):
            raise InvalidInput("METADATA_NOT_REGULAR")
        if before.st_size > MAX_METADATA_BYTES:
            raise InvalidInput("METADATA_TOO_LARGE")
        fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            opened = os.fstat(fd)
            if _metadata_identity(opened) != _metadata_identity(before):
                raise InvalidInput("METADATA_CHANGED_DURING_READ")
            with os.fdopen(os.dup(fd), "rb") as stream:
                raw = stream.read(MAX_METADATA_BYTES + 1)
            after = os.fstat(fd)
            current = p.lstat()
            if len(raw) > MAX_METADATA_BYTES:
                raise InvalidInput("METADATA_TOO_LARGE")
            if (len(raw) != before.st_size or
                _metadata_identity(after) != _metadata_identity(before) or
                _metadata_identity(current) != _metadata_identity(before)):
                raise InvalidInput("METADATA_CHANGED_DURING_READ")
        finally:
            os.close(fd)
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_constant)
        canonical(obj)
        return obj
    except InvalidInput:
        raise
    except (OSError, UnicodeError, ValueError, RecursionError, OverflowError):
        raise InvalidInput("JSON_READ_ERROR") from None


def canonical(value):
    try:
        def visit(v):
            if type(v) is dict:
                if not all(type(k) is str for k in v):
                    raise InvalidInput("INVALID_JSON_TYPE")
                for x in v.values(): visit(x)
            elif type(v) is list:
                for x in v: visit(x)
            elif type(v) not in (str, int, float, bool, type(None)):
                raise InvalidInput("INVALID_JSON_TYPE")
            elif type(v) is float and not math.isfinite(v):
                raise InvalidInput("NONFINITE_NUMBER")
        visit(value)
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeError, RecursionError, OverflowError) as exc:
        if isinstance(exc, InvalidInput): raise
        raise InvalidInput("INVALID_JSON_VALUE") from None

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def fields(obj, required, optional=()):
    if type(obj) is not dict or not set(required) <= obj.keys() or obj.keys() - set(required) - set(optional):
        raise InvalidInput("INVALID_FIELDS")

def version(obj):
    if type(obj.get("schema_version")) is not int or obj["schema_version"] != 1:
        raise InvalidInput("UNSUPPORTED_SCHEMA")

def array(v, nonempty=False):
    if type(v) is not list or (nonempty and not v):
        raise InvalidInput("INVALID_ARRAY")
    return v

def content(v):
    if type(v) is not str or not v.strip():
        raise InvalidInput("INVALID_TEXT")
    return v

def identifier(v):
    if type(v) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", v):
        raise InvalidInput("INVALID_IDENTIFIER")
    return v

def sha(v):
    if type(v) is not str or not re.fullmatch(r"[a-f0-9]{64}", v):
        raise InvalidInput("INVALID_DIGEST")
    return v

def number(v):
    if type(v) not in (int, float) or (type(v) is float and not math.isfinite(v)):
        raise InvalidInput("INVALID_NUMBER")
    return v

def integer(v, minimum=0):
    if type(v) is not int or v < minimum:
        raise InvalidInput("INVALID_INTEGER")
    return v

def timestamp(v):
    if type(v) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", v):
        raise InvalidInput("INVALID_TIMESTAMP")
    try:
        x = datetime.fromisoformat(v.replace("Z", "+00:00"))
        return x.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise InvalidInput("INVALID_TIMESTAMP") from None

def interval(start, end):
    a, b = timestamp(start), timestamp(end)
    if a >= b: raise InvalidInput("INVALID_INTERVAL")
    return a, b

def unique(values):
    values = list(values)
    if len(values) != len(set(values)): raise InvalidInput("DUPLICATE_IDENTIFIER")
    return values
