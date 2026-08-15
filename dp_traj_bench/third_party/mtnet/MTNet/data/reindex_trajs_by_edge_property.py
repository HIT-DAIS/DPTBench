#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, csv, argparse

STOP = 0

def build_map(edge_property_path):
    """
    edge_property.txt: edge_idx,road_len,road_type,heading,WKT
    返回 raw_id -> idx(1..E) 的映射，其中 idx 为文件行号(从1开始)
    """
    mp = {}
    with open(edge_property_path, "r", encoding="utf-8") as f:
        idx = 0
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(",", 1)
            try:
                raw_id = int(parts[0])
            except Exception:
                continue
            idx += 1
            mp[raw_id] = idx
    return mp

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edge_property", required=True)
    ap.add_argument("--in_trajs", required=True)
    ap.add_argument("--out_trajs", required=True)
    ap.add_argument("--keep_last_stop_flag", action="store_true",
                    help="input trajs has extra last STOP flag; keep it (default: keep)")
    args = ap.parse_args()

    mp = build_map(args.edge_property)
    print("map size:", len(mp), "min_idx:", 1, "max_idx:", max(mp.values()) if mp else None)

    bad = 0
    total = 0
    os.makedirs(os.path.dirname(args.out_trajs), exist_ok=True)

    with open(args.in_trajs, "r", encoding="utf-8") as fin, \
         open(args.out_trajs, "w", encoding="utf-8") as fout:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            xs = [int(x) for x in line.split()]
            # 你的生成格式是 21个edge + 末尾stop_flag(0)，我们默认保留最后一位
            edges = xs

            out = []
            for e in edges:
                total += 1
                if e == STOP:
                    out.append(STOP)
                    continue
                ne = mp.get(e, STOP)  # 找不到就置 0
                if ne == STOP:
                    bad += 1
                out.append(ne)

            fout.write(" ".join(map(str, out)) + "\n")

    print("DONE reindex")
    print("out:", args.out_trajs)
    print("unknown mapped to 0:", bad, "/", total)

if __name__ == "__main__":
    main()
