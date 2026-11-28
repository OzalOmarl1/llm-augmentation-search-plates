# env/

Locked environment of the study: `requirements.lock` (65 packages; torch 2.11.0+cu128, torchvision 0.26.0+cu128, ultralytics 8.4.174, albumentations 2.0.8, numpy 2.4.6, opencv-python 5.0.0.93).

## Setup

Tested with Python 3.11 on Windows 11 Pro, NVIDIA GeForce RTX 4050 Laptop GPU (6 GB), CUDA 12.8.

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r env/requirements.lock --index-url https://download.pytorch.org/whl/cu128 --extra-index-url https://pypi.org/simple
```

Check:

```bash
python -c "import torch, ultralytics; print(torch.__version__, torch.cuda.is_available(), ultralytics.__version__)"
# 2.11.0+cu128 True 8.4.174
```

## Notes

- With `albumentations` installed, the default Ultralytics pipeline applies Blur, MedianBlur, ToGray and CLAHE with p = 0.01. The baseline and all policies ran in this same environment, so "default augmentation" means the default of Ultralytics 8.4.174 in this installed state, as stated in the paper.
- Set `PYTHONIOENCODING=utf-8`; file names and messages contain Turkish characters.
