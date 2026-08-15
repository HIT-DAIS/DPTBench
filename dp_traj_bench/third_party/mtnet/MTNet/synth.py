# synth.py
import os
import glob
import argparse
import torch

import mtnet
from util import config
from util.dataloader import load_trajs_raw


def tstrip(seq, stop_id=0):
    """Trim trailing stop_id (0) from a list[int]/tensor->list"""
    ridx = len(seq) - 1
    while ridx > 0 and seq[ridx] == stop_id:
        ridx -= 1
    return seq[:ridx + 1]


def find_latest_model(params_dir="./util/params"):
    """
    Prefer checkpoint_*.pth (Logger checkpoint), fallback to *_best.pth (EarlyStopping).
    """
    # 1) Logger-style checkpoints
    ckpts = sorted(glob.glob(os.path.join(params_dir, "checkpoint_*.pth")))
    if ckpts:
        return ckpts[-1]

    # 2) EarlyStopping best checkpoints
    bests = sorted(glob.glob(os.path.join(params_dir, "*_best.pth")))
    if bests:
        return bests[-1]

    raise FileNotFoundError(
        f"No checkpoint_*.pth or *_best.pth found in {params_dir}. "
        f"Please run train.py first or pass --ckpt explicitly."
    )


def load_state_dict_compat(model: torch.nn.Module, ckpt_path: str, device):
    """
    Compatible loader:
    - If ckpt is dict and contains 'state', use ckpt['state'] (Logger checkpoint_<ts>.pth)
    - Else assume it is a raw state_dict (EarlyStopping *_best.pth)
    """
    ckpt = torch.load(ckpt_path, map_location=device,weights_only=False)

    # Logger.save_history(): {'state': model.state_dict(), ...}
    if isinstance(ckpt, dict) and "state" in ckpt and isinstance(ckpt["state"], dict):
        state = ckpt["state"]
    else:
        # EarlyStopping usually saves raw state_dict
        state = ckpt

    # Load
    model.load_state_dict(state)
    return ckpt


@torch.no_grad()
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--ckpt",
        type=str,
        default=None,
        help="checkpoint path (default: latest in ./util/params/ ; prefer checkpoint_*.pth then *_best.pth)",
    )
    ap.add_argument("--m", type=int, default=20000, help="number of synthetic trajectories")
    ap.add_argument("--batch", type=int, default=1024, help="generation batch size")
    ap.add_argument("--out_dir", type=str, default=None, help="output dir (default: ./data/<CITY>/syn/)")
    ap.add_argument(
        "--trim_stop",
        action="store_true",
        help="trim trailing 0s when writing (recommended)",
    )
    args = ap.parse_args()

    ckpt_path = args.ckpt or find_latest_model(config.PARAM_BASE)
    print("Using ckpt:", ckpt_path, flush=True)

    # 1) load real data to sample (src edge, start dpt)
    (train_trajs, train_tdpts, _), _ = load_trajs_raw()
    trajs = train_trajs
    tdpts = train_tdpts
    N = trajs.size(0)

    # 2) load model
    model = mtnet.Model().to(config.device)
    load_state_dict_compat(model, ckpt_path, config.device)
    model.eval()

    # 3) outputs
    out_dir = args.out_dir or os.path.join(config.DATA_BASE, config.CITY, "syn")
    os.makedirs(out_dir, exist_ok=True)
    out_traj = os.path.join(out_dir, f"syn_trajs_m{args.m}.txt")
    out_cost = os.path.join(out_dir, f"syn_costs_m{args.m}.txt")

    # 4) generate
    written = 0
    # empty prefix costs: shape B×0 (Benchmarker style)
    empty_cost_prefix = torch.FloatTensor(args.batch, 0).to(config.device)

    with open(out_traj, "w") as f_traj, open(out_cost, "w") as f_cost:
        while written < args.m:
            B = min(args.batch, args.m - written)
            idx = torch.randint(0, N, (B,))

            # tb: src edge only, shape B×1
            tb = trajs[idx, :1].to(config.device)
            # dptb: start time only, shape B×1
            dptb = tdpts[idx, :1].to(config.device)
            costb = empty_cost_prefix[:B]  # B×0

            # samples_batch: B×(TRAJ_FIX_LEN-1)=B×20
            # samples_cost : B×20 (normalized)
            samples_batch, samples_cost = model.sample(tb, dptb, costb)

            full_traj = torch.cat([tb.cpu(), samples_batch.cpu()], dim=1)  # B×21
            samples_cost = samples_cost.cpu()  # B×20

            for i in range(B):
                traj_list = full_traj[i].tolist()

                if args.trim_stop:
                    traj_list = tstrip(traj_list, stop_id=config.STOP_EDGE)
                    if traj_list[-1] != config.STOP_EDGE:
                        traj_list.append(config.STOP_EDGE)

                f_traj.write(" ".join(map(str, traj_list)) + "\n")

                # costs correspond to generated edges (length 20).
                cost_list = samples_cost[i].tolist()

                if args.trim_stop:
                    # Trim costs to match until STOP appears in generated part
                    gen_edges = full_traj[i, 1:].tolist()  # 20 edges
                    cut = 0
                    for e in gen_edges:
                        cut += 1
                        if e == config.STOP_EDGE:
                            break
                    cost_list = cost_list[:cut]

                f_cost.write(" ".join(f"{c:.6f}" for c in cost_list) + "\n")

            written += B
            print(f"generated {written}/{args.m}", flush=True)

    print("DONE", flush=True)
    print("traj:", out_traj, flush=True)
    print("cost:", out_cost, flush=True)
    print("Note: costs are normalized in [0,1]; seconds = round(cost * TCOST_MAX).", flush=True)


if __name__ == "__main__":
    main()
