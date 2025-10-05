import numpy as np
import imageio as iio
import matplotlib; matplotlib.use('Agg')
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import io

def fig_to_rgb(fig):
    fig.canvas.draw()
    try:
        w, h = fig.canvas.get_width_height()
        buf = np.frombuffer(fig.canvas.tostring_rgb(), dtype=np.uint8)
        return buf.reshape((h, w, 3))
    except Exception:
        bio = io.BytesIO()
        # Guardar a PNG con tamaño fijo
        fig.savefig(bio, format="png", dpi=100)
        bio.seek(0)
        img = iio.imread(bio)
        # Si viene RGBA, quitar alfa
        if img.ndim == 3 and img.shape[-1] == 4:
            img = img[..., :3]
        return img
    except Exception:
        bio = io.BytesIO()
        fig.savefig(bio, format="png", bbox_inches="tight", dpi=100)
        bio.seek(0)
        img = iio.imread(bio)
        if img.ndim == 3 and img.shape[-1] == 4:
            img = img[..., :3]
        return img

def save_frames_as_gif(frames, out_path:str, interval_ms:int=300):
    """frames: list of (2D ndarray, title, cmap, vmin, vmax)"""
    imgs = []
    for arr, title, cmap, vmin, vmax in frames:
        fig, ax = plt.subplots(figsize=(5, 4))
        im = ax.imshow(arr, origin="lower", aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax)
        ax.set_title(title)
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        imgs.append(fig_to_rgb(fig))
        plt.close(fig)
    duration = max(0.02, interval_ms/1000)
    iio.mimsave(out_path, imgs, format='GIF', duration=duration, loop=0)
    return out_path
