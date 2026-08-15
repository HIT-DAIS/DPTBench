# PUTS

This is the project code for **PUTS: Privacy-Preserving and Utility-Enhancing Framework for Trajectory Synthesization**.

## Instructions

### 1. Install dependencies

PUTS is implemented in Python.

The main dependencies are:

- NumPy
- SciPy
- Pandas
- Matplotlib

You can install the required packages with:

```bash
pip install -r requirements.txt
```

or create a simple Conda environment manually:

```bash
conda create -n puts python=3.8
conda activate puts
pip install numpy scipy pandas matplotlib
```

### 2. How to run the code

- Entry is `Main.py`

- We provide a sample dataset under:

```text
./Dataset/Ucar/
```

- Run the program with:

```bash
python Main.py
```

- By default, the generated synthetic trajectories will be written to:

```text
./SyntheticDataset/Ucar/Test/
```

## Citation

The PUTS framework is described in the following paper:

```text
PUTS: Privacy-Preserving and Utility-Enhancing Framework for Trajectory Synthesization.
Xinyue Sun, Qingqing Ye, Haibo Hu, Jiawei Duan, Qiao Xue, Tianyu Wo, and Jie Xu.
IEEE Transactions on Knowledge and Data Engineering, 36(1): 296–310, 2024.
```

If you use this code, please cite:

```bibtex
@article{sun2024puts,
  title={PUTS: Privacy-Preserving and Utility-Enhancing Framework for Trajectory Synthesization},
  author={Sun, Xinyue and Ye, Qingqing and Hu, Haibo and Duan, Jiawei and Xue, Qiao and Wo, Tianyu and Xu, Jie},
  journal={IEEE Transactions on Knowledge and Data Engineering},
  volume={36},
  number={1},
  pages={296--310},
  year={2024},
  doi={10.1109/TKDE.2023.3288154}
}
```
