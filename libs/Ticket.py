import time
from datetime import datetime, timezone

def x_ss_req_ticket():
    current_time = datetime.now(timezone.utc)
    unix_timestamp = current_time.timestamp()
    milliseconds = unix_timestamp * 1000
    rounded_timestamp = round(milliseconds)
    x_ss_req_ticket = str(int(rounded_timestamp))

    return f'{x_ss_req_ticket}'
    
    
    