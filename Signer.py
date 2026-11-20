import time, ast, secrets, string, json
from libs import (x_Gorgon, x_ss_Stub, x_Ladon, x_Khronos, x_Argus, x_ss_req_ticket, User_Agent)


def Sign(params,payload,license_id=2142840551,aid=1233,sdk_version_str="v05.03.04-ov-android",sdk_version=168167488,platform=0,unix=int(time.time()),sec_device_id="AadCFwpTyztA5j9L"+''.join(secrets.choice(string.ascii_letters+string.digits) for _ in range(9))):
    return {
        'x-khronos':x_Khronos(),
        'x-ss-req-ticket':x_ss_req_ticket(),
        'x-ss-stub':x_ss_Stub(payload),
       'x-ladon':x_Ladon(str(unix),str(license_id),str(aid)),
        'x-gorgon':x_Gorgon(params,payload),
        'x-argus':x_Argus(params,None,unix,platform,license_id,sdk_version_str,sdk_version,sec_device_id),
        'User-Agent':User_Agent(params)}

if __name__ == "__main__":
    
    params = {
        "aid": "1233",
        "app_name": "musical_ly",
        "device_id": "1",
        "version_name": "47.7.3",
        "os_version": "12",
        "language": "tr",
        "device_type":"zeus"
    }
    
    payload = "a"

    xx=Sign(params=params, payload=payload)
    print(json.dumps(xx, indent=4, ensure_ascii=True))