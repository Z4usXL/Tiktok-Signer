import hashlib
from urllib.parse import urlencode

def x_ss_Stub(body="") -> str:
    if isinstance(body, dict):
        body = urlencode(body)

    x = hashlib.md5(body.encode("utf-8")).hexdigest().upper()
    return f'''{x}'''