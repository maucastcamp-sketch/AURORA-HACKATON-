from typing import List, Dict
def search_collections(keyword:str, bbox:List[float]=None, time_start:str=None, time_end:str=None)->List[Dict]:
    example = [{
        "short_name": "MERRA2",
        "title": "MERRA-2 tavg1_2d_slv_Nx (1-hour averaged)",
        "provider": "GES DISC",
        "opendap_url": "https://example-opendap/merra2",
        "time_range": ["1980-01-01", "present"]
    }, {
        "short_name": "GPM_IMERG",
        "title": "GPM IMERG Final Precipitation L3",
        "provider": "GES DISC",
        "opendap_url": "https://example-opendap/gpm_imerg",
        "time_range": ["2000-06-01", "present"]
    }]
    return example
