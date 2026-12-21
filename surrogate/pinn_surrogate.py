#!/usr/bin/env python3
"""
PINN Surrogate Wrapper for TLaser.
Loads equivalent numeric weights for bundled inference; custom checkpoints use PyTorch.
"""

from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
from scipy.signal import savgol_filter
from scipy.special import erf, expit
import hashlib
import json

# Import the model class from the local folder
sys.path.append(str(Path(__file__).resolve().parent))

class PINNSurrogate:
    def __init__(self, model_dir: Path):
        self.model_dir = model_dir
        
        # Load scale parameters
        scale_path = model_dir / "data" / "pinn_scale_params.npz" if (model_dir / "data").exists() else model_dir / "pinn_scale_params.npz"
        if not scale_path.exists():
            raise FileNotFoundError(f"Scale parameters not found at {scale_path}")
            
        data = np.load(str(scale_path))
        self.in_min = data["in_min"]
        self.in_max = data["in_max"]
        self.out_min = data["out_min"]
        self.out_max = data["out_max"]
        
        # Initialize and load model weights
        model_path = model_dir / "data" / "pinn_laser_model.pt" if (model_dir / "data").exists() else model_dir / "pinn_laser_model.pt"
        if not model_path.exists():
            raise FileNotFoundError(f"Model weights not found at {model_path}")
            
        numeric=model_path.with_name('pinn_inference_weights.npz')
        metadata=numeric.with_suffix('.json')
        if numeric.exists() and metadata.exists() and json.loads(metadata.read_text(encoding='utf-8'))['source_sha256']==hashlib.sha256(model_path.read_bytes()).hexdigest():
            with np.load(numeric,allow_pickle=False) as archive:
                self.weights={k:archive[k].copy() for k in archive.files}
        else:
            # Custom/older checkpoints retain their original compatibility path.
            import torch
            from model import PINNLaser
            torch.set_num_threads(1)
            self.model=PINNLaser(7,105)
            self.model.load_state_dict(torch.load(str(model_path),map_location='cpu',weights_only=True))
            self.model.eval()
            self.weights=None
        
    def predict(
        self,
        R1: float,
        R2: float,
        L_um: float,
        T0: float,
        I_active: float,
        w_active_um: float | None = None,
        d_active_um: float | None = None
    ) -> dict[str, np.ndarray | float]:
        """
        Instantly predicts laser performance metrics and profiles.
        """
        L = L_um * 1e-4  # cm
        w = (w_active_um if w_active_um is not None else 2.8) * 1e-4  # cm
        d = (d_active_um if d_active_um is not None else 0.342) * 1e-4  # cm
        
        # Input vector
        in_vec = np.array([R1, R2, L, T0, I_active, w, d], dtype=np.float32)
        
        # Scale
        scaled_in = (in_vec - self.in_min) / (self.in_max - self.in_min)
        
        # Predict
        if self.weights is not None:
            value=scaled_in.astype(np.float32)[None,:]
            for layer in (0,2,4):
                value=value@self.weights[f'net.{layer}.weight'].T+self.weights[f'net.{layer}.bias']
                value=.5*value*(1+erf(value/np.float32(np.sqrt(2.))))
            scaled_out=expit(value@self.weights['net.6.weight'].T+self.weights['net.6.bias'])[0]
        else:
            import torch
            with torch.no_grad():
                scaled_out=self.model(torch.FloatTensor(scaled_in).unsqueeze(0)).numpy().squeeze(0)
            
        # Unscale
        out_vec = scaled_out * (self.out_max - self.out_min) + self.out_min
        
        # Parse outputs
        P_opt = float(max(out_vec[0], 0.0))
        wpe = float(max(out_vec[1], 0.0))
        I_total = float(max(out_vec[2], 0.0))
        
        N_profile = np.clip(out_vec[3:54], a_min=1.0e15, a_max=None)
        P_profile = np.clip(out_vec[54:105], a_min=0.0, a_max=None)
        
        # Smooth profiles using Savitzky-Golay filter to ensure physical smoothness
        N_profile = np.clip(savgol_filter(N_profile, window_length=15, polyorder=3), a_min=1.0e15, a_max=None)
        P_profile = np.clip(savgol_filter(P_profile, window_length=15, polyorder=3), a_min=0.0, a_max=None)
        
        z_grid = np.linspace(0.0, L_um, 51)
        
        return {
            "P_opt": P_opt,
            "wpe": wpe,
            "I_total": I_total,
            "N": N_profile,
            "P": P_profile,
            "z_grid": z_grid
        }
