def get_hydrology_timeseries(lat:float, lon:float):
    import numpy as np
    t = np.arange(30)
    vals = 0.5 + 0.2*np.sin(t/3) + np.random.normal(0,0.05, size=t.shape)
    return {"t": t.tolist(), "values": vals.tolist()}
