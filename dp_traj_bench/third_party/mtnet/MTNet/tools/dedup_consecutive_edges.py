#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse

STOP = 0

def strip_tail_zeros(edges):
    # 去掉末尾 padding 0（保留中间 0 的情况，但正常不会有）
    n = len(edges)
    while n > 0 and edges[n-1] == 0:
        n -= 1
    return edges[:n]

def dedup_and_merge_cost(edges, costs):
    """
    edges: list[int], length L (<=21), 不含最后 stopflag
    costs: list[float], length 21 对应每个 edge 的 cost（padding 0）
           约定：costs[i] 是 edges[i] 这一步的 cost（你生成脚本就是这样）
    返回：new_edges, new_costs(对齐new_edges长度)
    合并规则：相邻重复边合并为一次，cost 相加到第一次出现的那步
    """
    if not edges:
        return [], []

    new_e = [edges[0]]
    new_c = [costs[0]]

    for i in range(1, len(edges)):
        e = edges[i]
        c = costs[i]
        if e == new_e[-1]:
            new_c[-1] += c
        else:
            new_e.append(e)
            new_c.append(c)

    return new_e, new_c

def pad_edges_and_costs(edges, costs, traj_fix_len=21):
    # pad 到固定长度 21
    if len(edges) > traj_fix_len:
        edges = edges[:traj_fix_len]
        costs = costs[:traj_fix_len]
    else:
        edges = edges + [0] * (traj_fix_len - len(edges))
        costs = costs + [0.0] * (traj_fix_len - len(costs))
    return edges, costs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_trajs", required=True)
    ap.add_argument("--in_tstamps", required=True)
    ap.add_argument("--out_trajs", required=True)
    ap.add_argument("--out_tstamps", required=True)
    ap.add_argument("--traj_fix_len", type=int, default=21)
    args = ap.parse_args()

    changed = 0
    merged_steps = 0
    n = 0

    with open(args.in_trajs, "r", encoding="utf-8") as ftr, \
         open(args.in_tstamps, "r", encoding="utf-8") as fts, \
         open(args.out_trajs, "w", encoding="utf-8") as otr, \
         open(args.out_tstamps, "w", encoding="utf-8") as ots:

        for line_tr, line_ts in zip(ftr, fts):
            n += 1
            tr = [int(x) for x in line_tr.split()]
            ts = [float(x) for x in line_ts.split()]

            if len(tr) != args.traj_fix_len + 1:
                raise RuntimeError("trajs line len != TRAJ_FIX_LEN+1 at line %d, got %d" % (n, len(tr)))
            if len(ts) != args.traj_fix_len + 1:
                raise RuntimeError("tstamps line len != TRAJ_FIX_LEN+1 at line %d, got %d" % (n, len(ts)))

            # 1) traj: 去掉最后 stopflag
            edges = tr[:-1]  # length=21
            # 2) 去掉 padding 0
            edges_stripped = strip_tail_zeros(edges)
            L = len(edges_stripped)

            # 3) costs: start_ts + 21 costs
            start_ts = ts[0]
            costs21 = ts[1:]  # length=21
            costs = costs21[:L]  # 对齐有效长度

            # 4) 合并相邻重复
            new_edges, new_costs = dedup_and_merge_cost(edges_stripped, costs)

            if len(new_edges) != len(edges_stripped):
                changed += 1
                merged_steps += (len(edges_stripped) - len(new_edges))

            # 5) pad 回 21
            new_edges, new_costs = pad_edges_and_costs(new_edges, new_costs, args.traj_fix_len)

            # 6) 写回：trajs 仍然 + stopflag
            otr.write(" ".join(map(str, new_edges + [STOP])) + "\n")
            ots.write("{:.2f} ".format(start_ts) + " ".join("{:.2f}".format(x) for x in new_costs) + "\n")

    print("DONE")
    print("lines:", n)
    print("changed_trajs:", changed)
    print("merged_steps_total:", merged_steps)

if __name__ == "__main__":
    main()
