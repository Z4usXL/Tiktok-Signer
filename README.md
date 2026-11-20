````markdown
# Tiktok Signer

TikTok API isteklerinde kullanılan imza algoritmalarını oluşturmak ve şifrelenmiş verileri çözümlemek için geliştirilmiş Python projesi.

## Features

- X-Gorgon Signature
- X-Argus Signature
- X-Ladon Signature
- X-Khronos Timestamp
- X-SS-Stub Generation
- X-SS-Req-Ticket Generation
- TikTok User-Agent Generation
- Argus Decoder
- Protobuf Decoder
- Ladon Decoder

## Project Structure

```text
İTiktok/
├── Signer.py
├── libs/
│   ├── Argus.py
│   ├── Gorgon.py
│   ├── Khronos.py
│   ├── Ladon.py
│   ├── Protobuf.py
│   ├── Simon.py
│   ├── Sm3.py
│   ├── Stub.py
│   ├── Ticket.py
│   ├── User_Agent.py
│   └── __init__.py
└── decrypt/
    ├── Argus-Decrypt.py
    ├── Ladon-decrypt.py
    └── libs/
        ├── Protobuf.py
        └── Simon.py
````

### Installation

Requirements:

* Python 3.9+

* PyCryptodome

Install dependencies:

```bash
python -m pip install pycryptodome
```

### Usage

Run the signer:

```bash
python Signer.py
```

### Using as a Module

```python
from Signer import Sign

params = {
    "aid": "1233",
    "app_name": "musical_ly",
    "device_id": "123456789",
    "version_name": "47.7.3",
    "os_version": "12",
    "language": "tr",
    "device_type": "Android"
}

payload = "request_body"

headers = Sign(
    params=params,
    payload=payload
)

print(headers)
```

### Decoder

Argus Decoder

```bash
python decrypt/Argus-Decrypt.py
```

Decodes X-Argus data and displays the decrypted Protobuf fields.

Ladon Decoder

```bash
python decrypt/Ladon-decrypt.py
```

Decodes X-Ladon data and extracts its internal values.

### Notes

* Signature outputs depend on request parameters, payload, timestamps and application version.

* Algorithm compatibility may change with TikTok updates.

* Use this project for educational, research and authorized testing purposes.

### License

No license specified.
