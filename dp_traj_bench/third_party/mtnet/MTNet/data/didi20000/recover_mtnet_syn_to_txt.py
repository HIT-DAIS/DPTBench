import os
import re
import math
import argparse


def load_edge_geometry(edge_file):
    edge2coords = {}

    with open(edge_file, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            parts = line.split(",", 4)
            if len(parts) < 5:
                continue

            try:
                edge_id = int(parts[0])
            except ValueError:
                continue

            wkt = parts[4]

            match = re.search(r"LINESTRING\s*\((.*)\)", wkt)
            if not match:
                continue

            coords = []
            for p in match.group(1).split(","):
                try:
                    lon, lat = map(float, p.strip().split())
                    coords.append((lon, lat))
                except Exception:
                    continue

            if coords:
                edge2coords[edge_id] = coords

    print(f"[EDGE] loaded={len(edge2coords)} from {edge_file}", flush=True)
    return edge2coords


def load_synthetic_edge_trajs(traj_file, stop_id=0):
    trajs = []

    with open(traj_file, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            edges = []
            for x in line.split():
                try:
                    e = int(x)
                except ValueError:
                    continue

                if e == stop_id:
                    break

                edges.append(e)

            trajs.append(edges)

    print(f"[LOAD] trajs={len(trajs)} from {traj_file}", flush=True)
    return trajs


def edge_seq_to_start_points(edge_seq, edge2coords):
    points = []

    for e in edge_seq:
        coords = edge2coords.get(e)
        if not coords:
            continue

        # 每条道路段只取起点
        points.append(coords[0])

    return points


def interpolate_between_points(p1, p2, max_step):
    lon1, lat1 = p1
    lon2, lat2 = p2

    dlon = lon2 - lon1
    dlat = lat2 - lat1

    dist = math.sqrt(dlon * dlon + dlat * dlat)
    n_insert = max(0, int(math.ceil(dist / max_step)) - 1)

    inserted = []
    for i in range(1, n_insert + 1):
        r = i / (n_insert + 1)
        lon = lon1 + r * dlon
        lat = lat1 + r * dlat
        inserted.append((lon, lat))

    return inserted


def interpolate_trajectory(points, max_step=0.0005, max_points=100):
    if len(points) <= 1:
        return points

    out = [points[0]]

    for i in range(len(points) - 1):
        p1 = points[i]
        p2 = points[i + 1]

        inserted = interpolate_between_points(p1, p2, max_step=max_step)
        out.extend(inserted)
        out.append(p2)

        if max_points is not None and len(out) >= max_points:
            return out[:max_points]

    return out


def save_as_txt(edge_trajs, edge2coords, out_file, max_step=0.0005, max_points=100, min_points=2):
    kept = 0
    skipped = 0

    with open(out_file, "w") as f:
        for tid, edge_seq in enumerate(edge_trajs):
            points = edge_seq_to_start_points(edge_seq, edge2coords)

            if len(points) < min_points:
                skipped += 1
                continue

            points = interpolate_trajectory(
                points,
                max_step=max_step,
                max_points=max_points
            )

            if len(points) < min_points:
                skipped += 1
                continue

            f.write(f"#{kept}:\n")
            f.write(">0:")

            for lon, lat in points:
                f.write(f"{lon:.6f},{lat:.6f};")

            f.write("\n")
            kept += 1

    print(f"[SAVE] {out_file}", flush=True)
    print(f"[STAT] kept={kept}, skipped={skipped}", flush=True)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--edge_property", type=str, required=True)
    parser.add_argument("--syn_trajs", type=str, required=True)
    parser.add_argument("--out_txt", type=str, required=True)

    parser.add_argument("--stop_id", type=int, default=0)
    parser.add_argument("--max_step", type=float, default=0.0005)
    parser.add_argument("--max_points", type=int, default=100)
    parser.add_argument("--min_points", type=int, default=2)

    args = parser.parse_args()

    edge2coords = load_edge_geometry(args.edge_property)
    edge_trajs = load_synthetic_edge_trajs(args.syn_trajs, stop_id=args.stop_id)

    save_as_txt(
        edge_trajs=edge_trajs,
        edge2coords=edge2coords,
        out_file=args.out_txt,
        max_step=args.max_step,
        max_points=args.max_points,
        min_points=args.min_points,
    )


if __name__ == "__main__":
    main()