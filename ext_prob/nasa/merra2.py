from .common import open_opendap

def guess_merra2_url(date_str:str):
    yyyy = date_str[:4]; mm = date_str[5:7]; dd = date_str[8:10]
    stream = "400"
    base = "https://goldsmr4.gesdisc.eosdis.nasa.gov/opendap/MERRA2/M2T1NXSLV.5.12.4"
    return f"{base}/{yyyy}/{mm}/MERRA2_{stream}.tavg1_2d_slv_Nx.{yyyy}{mm}{dd}.nc4"

def load_merra2_t2m(date_str:str, override_url:str=None):
    url = override_url or guess_merra2_url(date_str)
    ds = open_opendap(url)
    var = "T2M" if "T2M" in ds else list(ds.data_vars)[0]
    return ds, var
