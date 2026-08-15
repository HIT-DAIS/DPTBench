#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import argparse
import torch
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_MTN_ROOT = os.path.abspath(os.path.join(_THIS_DIR, ".."))
if _MTN_ROOT not in sys.path:
    sys.path.insert(0, _MTN_ROOT)
# 只依赖 MTNet 自己的 dataloader/config
from util.dataloader import load_edgeadjs
from util import config

STOP = 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_trajs", required=True)
    ap.add_argument("--in_tstamps", required=True)
    ap.add_argument("--out_trajs", required=True)
    ap.add_argument("--out_tstamps", required=True)
    ap.add_argument("--traj_fix_len", type=int, default=21)
    args = ap.parse_args()

    adjs = load_edgeadjs()  # shape: [E+2, adj_dim+1], values are edge-ids (incl. 0 STOP column)

    n = 0
    cut_trajs = 0
    bad_steps_total = 0

    with open(args.in_trajs, "r", encoding="utf-8") as ftr, \
         open(args.in_tstamps, "r", encoding="utf-8") as fts, \
         open(args.out_trajs, "w", encoding="utf-8") as otr, \
         open(args.out_tstamps, "w", encoding="utf-8") as ots:

        for line_tr, line_ts in zip(ftr, fts):
            n += 1
            tr = [int(x) for x in line_tr.split()]
            ts = [float(x) for x in line_ts.split()]

            if len(tr) != args.traj_fix_len + 1:
                raise RuntimeError(f"Line {n}: traj len={len(tr)} != {args.traj_fix_len+1}")
            if len(ts) != args.traj_fix_len + 1:
                raise RuntimeError(f"Line {n}: tstamps len={len(ts)} != {args.traj_fix_len+1}")

            # traj edges（去掉最后 stopflag）
            edges = tr[:-1]                  # len=21
            start_ts = ts[0]
            costs = ts[1:]                   # len=21

            # 扫描每一步转移是否在邻接表中：edges[i] -> edges[i+1]
            # 若不合法，则从 i+1 开始全部截断为 0
            cut_at = None
            for i in range(args.traj_fix_len - 1):
                cur = edges[i]
                nxt = edges[i+1]
                # 如果 cur 已经是 0，则后面应该全是 0；直接结束
                if cur == 0:
                    cut_at = i+1
                    break

                # adjs[cur] 是一个候选后继 edge-id 列表；检查 nxt 是否在其中
                # 注意：adjs 是 torch tensor
                if not bool((adjs[cur] == nxt).any().item()):
                    cut_at = i+1
                    break

            if cut_at is not None:
                cut_trajs += 1
                # 统计一下从 cut_at 开始被截断的步数（粗略）
                bad_steps_total += (args.traj_fix_len - cut_at)

                # 从 cut_at 开始全部置 0（包括 edges 和 costs）
                for j in range(cut_at, args.traj_fix_len):
                    edges[j] = 0
                    costs[j] = 0.0

            # 写回：保持原格式（21 edge + 末尾 stopflag 0）
            otr.write(" ".join(map(str, edges + [STOP])) + "\n")
            ots.write("{:.2f} ".format(start_ts) + " ".join("{:.2f}".format(x) for x in costs) + "\n")

    print("DONE enforce adjacency")
    print("lines:", n)
    print("cut_trajs:", cut_trajs)
    print("bad_steps_total:", bad_steps_total)
    print("out_trajs:", args.out_trajs)
    print("out_tstamps:", args.out_tstamps)

if __name__ == "__main__":
    main()
