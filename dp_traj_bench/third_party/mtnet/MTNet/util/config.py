# util/config.py
import os
import torch

# -----------------------------
# Basic paths
# -----------------------------
CITY = 'didi20000'
PARAM_BASE = './util/params/'
DATA_BASE = './data/'

# Allow override from environment
CITY = os.getenv("MTNET_CITY", CITY)
PARAM_BASE = os.getenv("MTNET_PARAM_BASE", PARAM_BASE)
DATA_BASE = os.getenv("MTNET_DATA_BASE", DATA_BASE)

RES_FILE = 'res.csv'

# -----------------------------
# Training hyperparams
# -----------------------------
# 原来是 8192，训练 16000 条时每个 epoch 只有约 2 个 batch，训练不充分
BATCH_SIZE = 512

# 原来是 5，epoch 太少，模型基本没有充分训练
EPOCHS = 10

# 原始数据 loaded 时 TL=21，模型配置中通常使用前 20 步预测后续 / 终点
TRAJ_FIX_LEN = 21

THRESHOLD = 100
LAMBDA = 0.11

LSTMS_NUM = 2
L2_NUM = 1

device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')

# Allow env override for batch and epochs
try:
    BATCH_SIZE = int(os.getenv("MTNET_BATCH_SIZE", str(BATCH_SIZE)))
except Exception:
    pass

try:
    EPOCHS = int(os.getenv("MTNET_EPOCHS", str(EPOCHS)))
except Exception:
    pass

# -----------------------------
# Data split & usage
# -----------------------------
USE_PER = 1.0
SPLIT_PER = 0.8

# Allow env override:
# - Normal training: SPLIT_PER=0.8
# - MIA isolated training: usually SPLIT_PER=1.0, USE_PER=1.0
try:
    USE_PER = float(os.getenv("MTNET_USE_PER", str(USE_PER)))
except Exception:
    pass

try:
    SPLIT_PER = float(os.getenv("MTNET_SPLIT_PER", str(SPLIT_PER)))
except Exception:
    pass

# -----------------------------
# Time graph settings
# -----------------------------
USE_TGRAPH = True

# half an hour
TRANGE_BASE = 1800

T_ONEDAY = 3600 * 24

# one day loop or one week loop
T_LOOP = T_ONEDAY if not USE_TGRAPH else T_ONEDAY * 7

# will be overwritten by dataloader based on data
TCOST_MAX = 6000

# -----------------------------
# Sequence / stop / epsilon
# -----------------------------
FIX_LEN = True

# True if there is extra 0 along trajectory line
TRIM_STOP = True

# NOTE:
# This is MTNet internal parameter.
# It is not DP epsilon unless you explicitly implement DP training.
EPSILON = 1e-3

# -----------------------------
# Road / edge features
# -----------------------------
ROAD_TYPES = 7
HEADING_DIM = 2
ROAD_LEN_DIM = 1

PROPERTY_DIM = ROAD_TYPES + HEADING_DIM + ROAD_LEN_DIM

ADJ_MASK = -1
STOP_EDGE = 0

PIDX = {
    'id': 0,
    'len': 1,
    'road_type': 2,
    'heading': 3,
    'WKT': 4
}

# -----------------------------
# Random seed
# -----------------------------
# Seed will be controlled in dataloader via env MTNET_SEED if supported.
MTNET_SEED = int(os.getenv("MTNET_SEED", "42"))

# -----------------------------
# DP-SGD settings
# -----------------------------
# 开关：0/1
DP_ENABLED = bool(int(os.getenv("MTNET_DP", "1")))

# Manual DP-SGD clipping threshold C
DP_MAX_GRAD_NORM = float(os.getenv("MTNET_DP_MAX_GRAD_NORM", "1.0"))

# Noise multiplier sigma
DP_NOISE_MULTIPLIER = float(os.getenv("MTNET_DP_NOISE_MULTIPLIER", "1.1"))

# Delta: usually 1 / N
DP_DELTA = float(os.getenv("MTNET_DP_DELTA", "1e-5"))

# Secure RNG: slower but safer. For reproducible experiments, keep 0.
DP_SECURE_RNG = bool(int(os.getenv("MTNET_DP_SECURE_RNG", "0")))