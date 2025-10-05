import os, requests, xarray as xr

def earthdata_session():
    s = requests.Session()
    token = os.getenv("EARTHDATA_TOKEN")
    if token:
        s.headers["Authorization"] = f"Bearer {token}"
        return s
    from requests.auth import HTTPBasicAuth
    user = os.getenv("EARTHDATA_USERNAME"); pwd  = os.getenv("EARTHDATA_PASSWORD")
    if user and pwd:
        s.auth = HTTPBasicAuth(user, pwd)
    return s

def open_opendap(url:str):
    s = earthdata_session()
    return xr.open_dataset(url, engine="pydap", session=s)
