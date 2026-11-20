from urllib.parse import parse_qs

def User_Agent(params):
    if isinstance(params, str):
        params = parse_qs(params)
        params = {k: v[0] for k, v in params.items()}

    language = params.get("language", "tr")
    locate = f"{language.lower()}_{language.upper()}"

    os = params.get("os_version", "")
    device_type = params.get("device_type", "")

    return f'''com.zhiliaoapp.musically/2024604030 (Linux; U; Android {os}; {locate}; {device_type}; Build/SKQ1.211006.001; Cronet/TTNetVersion:45466851 2026-07-20 QuicVersion:c3b23989 2026-06-25)'''