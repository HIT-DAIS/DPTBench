# util/dataloader.py
import math
import numbers
import numpy as np
import torch
from torch.utils.data import Dataset
from util import config
import random
import os


def normalization(x, dim=-1, eps: numbers.Real = 1e-5):
    mean = torch.mean(x, dim=dim, keepdim=True)
    std = torch.std(x, dim=dim, keepdim=True)
    return (x - mean) / (std + eps)


def _city_dir():
    # robust path join (avoid DATA_BASE + CITY string concat bugs)
    return os.path.join(config.DATA_BASE, config.CITY)


# Load from raw traj file with different lens
def load_trajs_raw():
    """
    Reads:
      <DATA_BASE>/<CITY>/trajs_demo.csv
      <DATA_BASE>/<CITY>/tstamps_demo.csv

    For MIA determinism, use env:
      MTNET_SEED, MTNET_SPLIT_PER, MTNET_USE_PER, MTNET_NO_SHUFFLE
    """
    trajs, tdpts, tcosts = [], [], []  # T+1, T, T
    lens = []

    city_dir = _city_dir()
    traj_path = os.path.join(city_dir, 'trajs_demo.csv')
    tstamp_path = os.path.join(city_dir, 'tstamps_demo.csv')

    if not os.path.exists(traj_path):
        raise FileNotFoundError(f"Cannot find traj file: {traj_path}")
    if not os.path.exists(tstamp_path):
        raise FileNotFoundError(f"Cannot find tstamp file: {tstamp_path}")

    with open(traj_path, "r") as ftraj:
        with open(tstamp_path, 'r') as ft:
            for line_traj, line_t in zip(ftraj, ft):
                line_traj = line_traj.strip()
                line_t = line_t.strip()
                if not line_traj or not line_t:
                    continue

                traj = [int(x) for x in line_traj.split()]
                if config.TRIM_STOP:
                    traj = traj[:-1]  # trim last stop_edge flag (the last column)

                if config.FIX_LEN and len(traj) > config.TRAJ_FIX_LEN:
                    continue

                lens.append(len(traj))
                traj += [0 for _ in range(len(traj), config.TRAJ_FIX_LEN)]

                tdpt = [float(x) for x in line_t.split()]

                # Need epoch + TRAJ_FIX_LEN costs => total TRAJ_FIX_LEN+1 floats
                need = config.TRAJ_FIX_LEN + 1
                if len(tdpt) < need:
                    tdpt = tdpt + [0.0] * (need - len(tdpt))
                elif len(tdpt) > need:
                    tdpt = tdpt[:need]

                tcost = tdpt[1:]  # length TRAJ_FIX_LEN

                if any([True if t >= 6000 else False for t in tcost]):
                    continue
                if any(map(math.isnan, tdpt)):
                    continue
                if any(map(math.isnan, tcost)):
                    continue

                tdpts.append(tdpt)      # len TRAJ_FIX_LEN+1
                tcosts.append(tcost)    # len TRAJ_FIX_LEN
                trajs.append(traj)      # len TRAJ_FIX_LEN

    trajs = torch.LongTensor(trajs)
    tdpts = torch.LongTensor(tdpts)
    tcosts = torch.FloatTensor(tcosts)

    # epoch offset + loop projection
    tdpts[:, 0] = (tdpts[:, 0] + 8 * 3600) % config.T_LOOP
    for i in range(1, config.TRAJ_FIX_LEN + 1):
        tdpts[:, i] = ((tdpts[:, i - 1] + tdpts[:, i]) % config.T_LOOP)

    # update max cost
    max_cost = tcosts.max().detach().item() if tcosts.numel() > 0 else 0.0
    if max_cost <= 0:
        max_cost = 1.0  # avoid division by zero
    config.TCOST_MAX = max_cost

    tdpts = tdpts[:, 1:-1]
    tcosts = tcosts[:, 1:] / config.TCOST_MAX

    assert tdpts.size() == tcosts.size() and trajs[:, 1:].size() == tdpts.size()

    # split
    split_point = int(len(trajs) * config.SPLIT_PER)
    used_training = int(config.USE_PER * split_point)

    # deterministic shuffle (important for MIA)
    seed_env = os.getenv("MTNET_SEED", None)
    if seed_env is not None:
        try:
            random.seed(int(seed_env))
        except Exception:
            pass

    no_shuffle = os.getenv("MTNET_NO_SHUFFLE", "0").strip() in ("1", "true", "True", "yes", "YES")
    if not no_shuffle:
        shuffle_idx = list(range(len(trajs)))
        random.shuffle(shuffle_idx)
        trajs = trajs[shuffle_idx]
        tdpts = tdpts[shuffle_idx]
        tcosts = tcosts[shuffle_idx]

    print('%s loaded, TL=%d\t#trajs=%d (Tr=%d,Te=%d)\tPeriod=%ds\tMAX_COST=%d\tAVG_TCOST=%.1f\tAVG_LEN=%.1f' % (
        config.CITY, config.TRAJ_FIX_LEN, trajs.shape[0], used_training, trajs.shape[0] - split_point, config.T_LOOP,
        config.TCOST_MAX, tcosts.sum(-1).mean().item() * config.TCOST_MAX, np.array(lens).mean()), flush=True)

    return (trajs[:used_training], tdpts[:used_training], tcosts[:used_training]), \
           (trajs[split_point:], tdpts[split_point:], tcosts[split_point:])


def load_eproperty(pname, dtype=float):
    edge_property = [dtype(0)]
    with open(os.path.join(_city_dir(), 'edge_property.txt')) as f:
        for line in f:
            line = line.strip().split(',', maxsplit=4)
            edge_property.append(dtype(line[config.PIDX[pname]]))
    return edge_property


def load_edgeproperties():
    edge_property = [[0 for _ in range(config.PROPERTY_DIM)]]
    roadtype_emb = np.eye(config.ROAD_TYPES)
    with open(os.path.join(_city_dir(), 'edge_property.txt')) as f:
        for line in f:
            line = line.split(',')
            rad = float(line[config.PIDX['heading']]) / 180. * math.pi - math.pi
            edge_property.append([*roadtype_emb[int(line[config.PIDX['road_type']])],
                                  float(line[config.PIDX['len']]), rad, math.sin(rad)])
    edge_property += [[0 for _ in range(config.PROPERTY_DIM)]]
    edge_property = torch.Tensor(edge_property)
    edge_property[:, config.ROAD_TYPES:] = normalization(edge_property[:, config.ROAD_TYPES:], dim=-1)
    return edge_property


def load_edgeadjs():
    adjs = []
    with open(os.path.join(_city_dir(), 'edge_adj.txt'), 'r') as f:
        for line in f:
            adjs.append([int(e) for e in line.strip(',').split(',')])
        adjs = [[-1 for _ in range(len(adjs[0]))]] + adjs + [[-1 for _ in range(len(adjs[0]))]]
    adjs = torch.cat([torch.LongTensor(adjs), torch.zeros(len(adjs), 1, dtype=torch.long)], dim=-1)
    adjs[adjs == -1] = adjs.size(0) - 1
    return adjs


def load_time_emb():
    init_values = torch.FloatTensor(7 * 48, 32)
    with open(os.path.join(_city_dir(), 'temporal_32.emb'), 'r') as f:
        rows, emb_size = f.readline().split()
        assert int(rows) == 7 * 48 and int(emb_size) == 32
        for line in f:
            line = line.split()
            idx, emb_vec = int(line[0]), torch.Tensor(list(map(float, line[1:])))
            init_values[idx] = emb_vec
        return init_values


class GenDataset(Dataset):
    def __init__(self, adjs, trajs, tdpts, tcosts):
        assert trajs[:, 1:].size() == tdpts.size() and tdpts.size() == tcosts.size()
        self.trajs = trajs
        t_bins = (config.T_LOOP // config.TRANGE_BASE)
        self.dpt_slots = torch.div(tdpts, config.TRANGE_BASE, rounding_mode='floor').long() % t_bins
        self.tcosts = tcosts
        self.adjs = adjs  # shape: [#edges(+pads), deg(+stopcol)]

    def __len__(self):
        return self.trajs.size(0)

    def __getitem__(self, index):
        traj = self.trajs[index]          # len = TRAJ_FIX_LEN (=21)
        prev = traj[:-1]                  # len = 20
        nxt = traj[1:]                    # len = 20

        row = self.adjs[prev]             # [20, deg]
        eq = (row == nxt.unsqueeze(-1))   # [20, deg]

        # For normal case: each row has exactly one True.
        # But if no match exists (rare but possible in tiny subsets),
        # force to STOP column (the last column we appended in load_edgeadjs()).
        has = eq.any(dim=-1)              # [20]
        y = eq.long().argmax(dim=-1)      # [20], returns 0 when all False
        y[~has] = row.size(1) - 1         # last col is STOP_EDGE=0

        return (prev, self.dpt_slots[index], self.tcosts[index], y)
