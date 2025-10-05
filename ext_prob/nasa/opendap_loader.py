import xarray as xr
import numpy as np
def open_dataset_stub(opendap_url:str, shape=(16,16)):
    data = np.linspace(0,1,num=shape[0]*shape[1]).reshape(shape)
    ds = xr.Dataset(
        data_vars=dict(var=(("y","x"), data)),
        coords=dict(y=np.arange(shape[0]), x=np.arange(shape[1])),
        attrs=dict(source="synthetic", url=opendap_url),
    )
    return ds
