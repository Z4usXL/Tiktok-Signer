import json
import hashlib
import random
import hmac
from urllib.parse import urlparse, parse_qs
from typing import Optional, Union, Dict


class TiktokXGorgon:
    def __init__(self):
        self._signing_key = "97551682"
        self._app_id = "1233"
        self._initialization_vector = "7263291a"
    
    def _encode_varint(self, value: int) -> bytes:
        encoded_bytes = []
        while True:
            byte = value & 0x7F
            value >>= 7
            if value:
                encoded_bytes.append(byte | 0x80)
            else:
                encoded_bytes.append(byte)
                break
        return bytes(encoded_bytes)
    
    def _encode_field(self, field_type: int, data: bytes) -> bytes:
        field_tag = (field_type << 3) | 2
        return self._encode_varint(field_tag) + self._encode_varint(len(data)) + data
    
    def _serialize_field(self, field_type: int, content: Union[str, bytes]) -> bytes:
        if isinstance(content, str):
            content = content.encode('utf-8')
        return self._encode_field(field_type, content)
    
    def _serialize_parameters(
        self, 
        field_type: int, 
        parameters: Optional[Union[Dict, str]] = None,
        url: Optional[str] = None
    ) -> bytes:
        if parameters is None and url:
            parsed_url = urlparse(url)
            query_params = parse_qs(parsed_url.query)
            parameters = {k: v[0] for k, v in query_params.items()}
        
        if parameters is None:
            return b""
        
        if isinstance(parameters, dict):
            json_string = json.dumps(parameters, separators=(",", ":"))
        elif not isinstance(parameters, str):
            json_string = str(parameters)
        else:
            json_string = parameters
            
        return self._serialize_field(field_type, json_string)
    
    def _build_signature_base(
        self,
        query_params: Optional[Dict] = None,
        cookies: Optional[Dict] = None,
        request_body: Optional[Dict] = None,
        url: Optional[str] = None
    ) -> bytes:
        signature_base = b""
        signature_base += self._serialize_parameters(1, query_params, url)
        signature_base += self._serialize_parameters(2, cookies)
        signature_base += self._serialize_parameters(3, request_body)
        return signature_base
    
    def generate(
        self,
        query_params: Optional[Dict] = None,
        cookies: Optional[Dict] = None,
        request_body: Optional[Dict] = None,
        url: Optional[str] = None
    ) -> Dict[str, str]:
        signature_base = self._build_signature_base(
            query_params=query_params,
            cookies=cookies,
            request_body=request_body,
            url=url
        )
        
        message = (
            signature_base + 
            self._initialization_vector.encode() + 
            self._app_id.encode()
        )
        
        hmac_digest = hmac.new(
            self._signing_key.encode(),
            message,
            hashlib.md5
        ).hexdigest()
        
        random_a = f"{random.randint(0, 0xFFFF):04x}"
        random_b = f"{random.randint(0, 0xFFFF):04x}"
        random_c = f"{random.randint(0, 0xFFFF):04x}"
        
        gorgon_signature = f"8404{random_a}{random_b}0000{hmac_digest}{random_c}"
        
        return f'''{gorgon_signature}'''

from urllib.parse import urlencode

def x_Gorgon(params, payload):
    if isinstance(params, dict):
        params = urlencode(params)

    if isinstance(payload, dict):
        payload = urlencode(payload)

    gorgon = TiktokXGorgon()
    x = gorgon.generate(
        query_params=params,
        request_body=payload
    )
    return x