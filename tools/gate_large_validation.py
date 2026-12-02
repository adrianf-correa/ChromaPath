"""Memory-bounded implementation of the unchanged fixed-palette proxy."""
from unittest.mock import patch
import numpy as np
from tools import development_oos_review as review
from tools.development_oos_scope_evaluate import independent_details


def nearest_colors_bands(image,palette):
    colors=np.asarray(palette,dtype=np.float64);flat=np.asarray(image).reshape(-1,3)
    out=np.empty(len(flat),dtype=np.int32)
    for i in range(0,len(flat),16384):
        x=flat[i:i+16384].astype(np.float64)
        distances=(x*x).sum(axis=1)[:,None]+(colors*colors).sum(axis=1)[None,:]-2*x@colors.T
        out[i:i+16384]=distances.argmin(axis=1)
    return out.reshape(image.shape[:2])


def independent(row,fit,result):
    # Formula, block length, tie policy and all other validation functions stay
    # unchanged. Only the location of the float64 allocation changes.
    with patch.object(review,'nearest_colors',nearest_colors_bands):
        return independent_details(row,fit,result)
