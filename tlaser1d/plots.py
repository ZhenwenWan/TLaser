"""Standalone scientific figures from accepted simulator fields."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def overview(result,output):
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    points=result["points"]
    v=np.array([p["voltage_V"] for p in points])
    i=np.array([p["current_A"] for p in points])*1e3
    p=np.array([p["optical_power_W"] for p in points])*1e3
    fig,axes=plt.subplots(2,2,figsize=(11,7),layout="constrained")
    ax=axes[0,0]
    ax.plot(i,p,"o-",color="#087f8c",label="Total output")
    ax.set(xlabel="Terminal current (mA)",ylabel="Optical power (mW)",title="L–I characteristic")
    ax.grid(alpha=.2)
    ax=axes[0,1]
    ax.plot(v,i,"o-",color="#375fa0")
    ax.set(xlabel="Forward bias (V)",ylabel="Terminal current (mA)",title="I–V characteristic")
    ax.grid(alpha=.2)
    for profile in result["profiles"][-3:]:
        z=np.array(profile["x_m"])*1e6
        axes[1,0].plot(z,profile["temperature_K"],label=f"{profile['voltage_V']:g} V")
    axes[1,0].set(xlabel="Depth (µm)",ylabel="Temperature (K)",title="Five-layer thermal profiles")
    axes[1,0].legend()
    axes[1,0].grid(alpha=.2)
    mode=result["mode"]
    z=np.array(mode["x_m"])*1e6
    intensity=np.array(mode["intensity_m1"])/1e6
    ax=axes[1,1]
    ax.plot(z,intensity,color="#087f8c")
    ends=np.cumsum([layer["thickness_um"] for layer in result["config"]["layers"]])
    ax.axvspan(ends[1],ends[2],color="#64d5b5",alpha=.35,label="Active layer")
    for end in ends[:-1]:
        ax.axvline(end,color="#aab7c8",linewidth=.7)
    ax.set(xlabel="Depth (µm)",ylabel="Normalized intensity (µm⁻¹)",
        title=f"TE0 mode · confinement {mode['confinement']:.3f}")
    ax.legend()
    fig.suptitle("TLaser1D · illustrative five-layer effective homojunction",fontsize=15)
    for ext in ("png","svg"):
        path=output/f"overview.{ext}"
        fig.savefig(path,dpi=180)
        if ext=="svg":
            path.write_text("\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines())+"\n",encoding="utf-8")
    plt.close(fig)
    return output/"overview.png"
