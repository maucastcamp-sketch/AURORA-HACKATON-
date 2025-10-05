from .common import open_opendap

def guess_imerg_url(date_str:str):
    yyyy = date_str[:4]; mm = date_str[5:7]
    base = "https://gpm1.gesdisc.eosdis.nasa.gov/opendap/imerg/gis/final/"
    return f"{base}{yyyy}/{mm}/imerg_cal_0.1deg_monthly_{yyyy}{mm}.nc4"

def load_imerg_precip(date_str:str, override_url:str=None):
    url = override_url or guess_imerg_url(date_str)
    ds = open_opendap(url)
    var = "precipitationCal" if "precipitationCal" in ds else list(ds.data_vars)[0]
    return ds, var
