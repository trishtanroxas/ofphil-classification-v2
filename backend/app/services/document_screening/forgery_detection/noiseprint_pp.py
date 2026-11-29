# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
# Copyright (c) 2023 Image Processing Research Group of University Federico II of Naples ('GRIP-UNINA').
#
# All rights reserved.
# This work should only be used for nonprofit purposes.
#
# By downloading and/or using any of these files, you implicitly agree to all the
# terms of the license, as specified in the document LICENSE.txt
# (included in this package) and online at
# http://www.grip.unina.it/download/LICENSE_OPEN.txt
#
# Adapted for standalone NoisePrint++ (dncnn.*) feature extraction in OFPHIL
# (non-profit academic thesis research). Original DnCNN author: davide.cozzolino.
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
"""
Standalone NoisePrint++ Feature Extractor (GRIP-UNINA TruFor DnCNN).

Loads ONLY the `dncnn.*` weights from the official TruFor checkpoint
(`models/phase_04/trufor/trufor.pth.tar`) with strict key verification.
Does not load TruFor's CmNeXt / localization / detection heads.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, Optional, Tuple

import torch
import torch.nn as nn

DEFAULT_TRUFOR_CHECKPOINT = (
    Path(__file__).resolve().parents[5] / "models" / "phase_04" / "trufor" / "trufor.pth.tar"
)


def conv_with_padding(
    in_planes: int,
    out_planes: int,
    kernelsize: int,
    stride: int = 1,
    dilation: int = 1,
    bias: bool = False,
    padding: Optional[int] = None,
) -> nn.Conv2d:
    if padding is None:
        padding = kernelsize // 2
    return nn.Conv2d(
        in_planes,
        out_planes,
        kernel_size=kernelsize,
        stride=stride,
        dilation=dilation,
        padding=padding,
        bias=bias,
    )


def conv_init(conv: nn.Conv2d, act: str = "linear") -> None:
    n = conv.kernel_size[0] * conv.kernel_size[1] * conv.out_channels
    conv.weight.data.normal_(0, math.sqrt(2.0 / n))


def batchnorm_init(m: nn.BatchNorm2d, kernelsize: int = 3) -> None:
    n = kernelsize**2 * m.num_features
    m.weight.data.normal_(0, math.sqrt(2.0 / n))
    m.bias.data.zero_()


def make_activation(act: Optional[str]) -> Optional[nn.Module]:
    if act is None or act == "linear":
        return None
    if act == "relu":
        return nn.ReLU(inplace=True)
    if act == "tanh":
        return nn.Tanh()
    if act == "leaky_relu":
        return nn.LeakyReLU(inplace=True)
    if act == "softmax":
        return nn.Softmax(dim=1)
    raise ValueError(f"Unsupported activation: {act}")


def make_net(
    nplanes_in: int,
    kernels,
    features,
    bns,
    acts,
    dilats,
    bn_momentum: float = 0.1,
    padding: Optional[int] = None,
) -> nn.Sequential:
    depth = len(features)
    if len(features) != len(kernels):
        raise ValueError("features and kernels must have identical length")

    layers = []
    for i in range(depth):
        in_feats = nplanes_in if i == 0 else features[i - 1]
        elem = conv_with_padding(
            in_feats,
            features[i],
            kernelsize=kernels[i],
            dilation=dilats[i],
            padding=padding,
            bias=not bns[i],
        )
        conv_init(elem, act=acts[i])
        layers.append(elem)

        if bns[i]:
            bn_layer = nn.BatchNorm2d(features[i], momentum=bn_momentum)
            batchnorm_init(bn_layer, kernelsize=kernels[i])
            layers.append(bn_layer)

        act_layer = make_activation(acts[i])
        if act_layer is not None:
            layers.append(act_layer)

    return nn.Sequential(*layers)


class DnCNN(nn.Module):
    """Official GRIP-UNINA DnCNN architecture used for NoisePrint++."""

    def __init__(
        self,
        nplanes_in: int = 3,
        nplanes_out: int = 1,
        features: int = 64,
        kernel: int = 3,
        depth: int = 17,
        activation: str = "relu",
        residual: bool = False,
        bn: bool = True,
        lastact: Optional[str] = None,
        bn_momentum: float = 0.10,
        padding: Optional[int] = None,
    ) -> None:
        super().__init__()
        self.residual = residual
        self.nplanes_out = nplanes_out
        self.nplanes_in = nplanes_in

        kernels = [kernel] * depth
        feats = [features] * (depth - 1) + [nplanes_out]
        bns = [False] + [bn] * (depth - 2) + [False]
        dilats = [1] * depth
        acts = [activation] * (depth - 1) + [lastact]
        self.layers = make_net(
            nplanes_in,
            kernels,
            feats,
            bns,
            acts,
            dilats=dilats,
            bn_momentum=bn_momentum,
            padding=padding,
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        shortcut = x
        out = self.layers(x)
        if self.residual:
            nshortcut = min(self.nplanes_in, self.nplanes_out)
            out[:, :nshortcut, :, :] = out[:, :nshortcut, :, :] + shortcut[:, :nshortcut, :, :]
        return out


class NoisePrintPlusPlusExtractor:
    """
    Standalone NoisePrint++ feature extractor for OFPHIL Pipeline 1.

    Input:  RGB float32 tensor of shape (B, 3, H, W) normalized to [0, 1].
    Output: Single-channel spatial noiseprint tensor of shape (B, 1, H, W).
    """

    def __init__(
        self,
        checkpoint_path: Optional[Path | str] = None,
        device: Optional[str | torch.device] = None,
    ) -> None:
        self.checkpoint_path = Path(checkpoint_path) if checkpoint_path else DEFAULT_TRUFOR_CHECKPOINT
        self.device = torch.device(device) if device else torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )
        self.model: Optional[DnCNN] = None
        self.loaded_keys_count: int = 0

    def load(self) -> DnCNN:
        if not self.checkpoint_path.exists():
            raise FileNotFoundError(
                f"Official TruFor checkpoint not found at: {self.checkpoint_path}"
            )

        raw = torch.load(str(self.checkpoint_path), map_location="cpu", weights_only=False)
        if not isinstance(raw, dict) or "state_dict" not in raw:
            raise ValueError(
                f"Unexpected TruFor checkpoint format at {self.checkpoint_path}: missing 'state_dict'."
            )

        state_dict: Dict[str, torch.Tensor] = raw["state_dict"]
        dncnn_sd: Dict[str, torch.Tensor] = {}
        for k, v in state_dict.items():
            sub_k: Optional[str] = None
            if k.startswith("dncnn."):
                sub_k = k[len("dncnn."):]
            elif k.startswith("module.dncnn."):
                sub_k = k[len("module.dncnn."):]
            if sub_k is not None:
                if not sub_k.startswith("layers."):
                    sub_k = f"layers.{sub_k}"
                dncnn_sd[sub_k] = v

        if not dncnn_sd:
            raise KeyError(
                f"No 'dncnn.*' keys found inside state_dict of {self.checkpoint_path}."
            )

        # Infer depth dynamically from conv weight keys in dncnn.layers.*
        conv_indices = sorted(
            {
                int(k.split(".")[1])
                for k in dncnn_sd
                if k.startswith("layers.") and k.endswith(".weight") and dncnn_sd[k].ndim == 4
            }
        )
        depth = len(conv_indices)
        first_w = dncnn_sd[f"layers.{conv_indices[0]}.weight"]
        last_w = dncnn_sd[f"layers.{conv_indices[-1]}.weight"]
        nplanes_in = int(first_w.shape[1])
        features = int(first_w.shape[0])
        kernel = int(first_w.shape[2])
        nplanes_out = int(last_w.shape[0])

        model = DnCNN(
            nplanes_in=nplanes_in,
            nplanes_out=nplanes_out,
            features=features,
            kernel=kernel,
            depth=depth,
            activation="relu",
            residual=False,
            bn=True,
            lastact=None,
        )

        # Strict loading: never silently ignore missing or unexpected keys
        incompatible = model.load_state_dict(dncnn_sd, strict=True)
        if incompatible.missing_keys or incompatible.unexpected_keys:
            raise RuntimeError(
                f"NoisePrint++ state_dict mismatch: missing={incompatible.missing_keys}, "
                f"unexpected={incompatible.unexpected_keys}"
            )

        model.to(self.device).eval()
        for param in model.parameters():
            param.requires_grad = False

        self.model = model
        self.loaded_keys_count = len(dncnn_sd)
        return model

    @torch.no_grad()
    def extract(self, rgb_tensor: torch.Tensor) -> torch.Tensor:
        if self.model is None:
            self.load()
        if rgb_tensor.ndim != 4 or rgb_tensor.shape[1] != 3:
            raise ValueError(f"Expected (B, 3, H, W) RGB tensor, got {tuple(rgb_tensor.shape)}")
        if rgb_tensor.dtype != torch.float32:
            rgb_tensor = rgb_tensor.float()

        x = rgb_tensor.to(self.device)
        out = self.model(x)
        if not torch.isfinite(out).all():
            raise RuntimeError("NoisePrint++ produced non-finite output values.")
        return out
