import numpy as np
import imageio as iio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import io

def fig_to_rgb(fig):
    fig.canvas.draw()
    try:
        w, h = fig.canvas.get_width_height()
        buf = np.frombuffer(fig.canvas.tostring_rgb(), dtype=np.uint8)
        return buf.reshape((h, w, 3))
    except Exception:
        bio = io.BytesIO()
        fig.savefig(bio, format="png", dpi=100)
        bio.seek(0)
        img = iio.imread(bio)
        if img.ndim == 3 and img.shape[-1] == 4:
            img = img[..., :3]
        return img

def frames_to_animation(frames, out_path, interval_ms=300):
    imgs = [fig_to_rgb(f) for f in frames]
    duration = max(0.02, interval_ms/1000.0)
    iio.mimsave(out_path, imgs, format="GIF", duration=duration, loop=0)
    return out_path
