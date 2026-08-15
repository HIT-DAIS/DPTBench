# train.py
import time
import math
import os

from util.dataloader import *
from util.helper import *
from torch.utils.data import DataLoader
import torch
import numpy as np
import mtnet


def _dp_epsilon_approx(noise_multiplier: float, sample_rate: float, steps: int, delta: float) -> float:
    """
    一个保守的近似估算（用于实验对比/调参）：epsilon ~ O(sample_rate * sqrt(steps) / noise)
    不是严格RDP会计，但能反映趋势：noise↑ -> eps↓；steps↑/q↑ -> eps↑
    """
    if noise_multiplier <= 0:
        return float("inf")
    if sample_rate <= 0:
        return 0.0
    # 常见近似：eps ≈ (q * sqrt(2 * steps * ln(1/delta))) / sigma
    return float(sample_rate * math.sqrt(2.0 * steps * math.log(1.0 / max(delta, 1e-30))) / noise_multiplier)


def _grad_l2_norm(params):
    total = 0.0
    for p in params:
        if p.grad is None:
            continue
        g = p.grad.detach()
        total += float(g.pow(2).sum().item())
    return math.sqrt(total)


def _zero_like_params(params):
    acc = []
    for p in params:
        acc.append(torch.zeros_like(p, device=p.device))
    return acc


def _add_inplace(acc_list, params, scale: float = 1.0):
    for a, p in zip(acc_list, params):
        if p.grad is None:
            continue
        a.add_(p.grad.detach(), alpha=scale)


def _set_grads_from_list(params, grad_list):
    for p, g in zip(params, grad_list):
        p.grad = g


def train_epoch_dp(gen, loader, optim):
    """
    手写 DP-SGD：
      对每个 batch 内的每个样本：
        - forward/backward 得到该样本梯度
        - per-sample L2 clip
        - 累积 clipped grads
      batch 完成后：
        - 取平均
        - 加 N(0, (sigma*C)^2) 噪声
        - optim.step()
    """
    params = [p for p in gen.parameters() if p.requires_grad]
    C = float(config.DP_MAX_GRAD_NORM)
    sigma = float(config.DP_NOISE_MULTIPLIER)

    loss_list, loss_x_list, loss_t_list, acc_loss_t_list = [], [], [], []

    gen.train()

    for (x, dpt, t, y) in loader:
        x = x.to(config.device)
        dpt = dpt.to(config.device)
        t = t.to(config.device).view(-1)
        y = y.to(config.device).view(-1)

        B = int(x.size(0))
        if B <= 0:
            continue

        TL = int(x.size(1)) if x.dim() >= 2 else int(getattr(config, "TRAJ_FIX_LEN", 21))

        t_flat = t.view(-1)
        y_flat = y.view(-1)

        clipped_sum = _zero_like_params(params)

        batch_loss = 0.0
        batch_loss_x = 0.0
        batch_loss_t = 0.0
        batch_acc_t = 0.0
        batch_valid = 0

        for j in range(B):
            optim.zero_grad(set_to_none=True)

            xj = x[j:j+1]
            dptj = dpt[j:j+1]

            if t_flat.numel() == B * TL:
                tj = t_flat[j * TL:(j + 1) * TL]
            else:
                tj = t_flat

            if y_flat.numel() == B * TL:
                yj = y_flat[j * TL:(j + 1) * TL]
            else:
                yj = y_flat

            pred_x, pred_t = gen(xj, dptj)

            L = int(min(pred_x.size(0), yj.numel(), tj.numel()))
            if L <= 0:
                continue

            idx = torch.arange(L, device=pred_x.device)
            yj_L = yj[:L]
            tj_L = tj[:L]

            loss_x_sum = -pred_x[idx, yj_L].sum()
            loss_t = pred_t[idx, yj_L] - tj_L

            stop_mask = (yj_L == config.STOP_EDGE)
            loss_t[stop_mask] = 0

            valid_nums = int((~stop_mask).sum().item())
            if valid_nums <= 0:
                valid_nums = 1

            loss = (loss_x_sum + config.LAMBDA * loss_t.abs().sum()) / valid_nums
            loss.backward()

            gnorm = _grad_l2_norm(params)
            coef = min(1.0, C / (gnorm + 1e-12))
            _add_inplace(clipped_sum, params, scale=coef)

            batch_loss += float(loss.item())
            batch_loss_x += float(loss_x_sum.item() / valid_nums)
            batch_loss_t += float(loss_t.abs().sum().item() / valid_nums)

            try:
                batch_acc_t += float(loss_t.detach().view(dptj.size()).sum(-1).abs().mean().item())
            except Exception:
                batch_acc_t += float(loss_t.detach().abs().mean().item())

            batch_valid += 1

        if batch_valid == 0:
            continue

        invB = 1.0 / float(B)
        avg_grads = [g.mul(invB) for g in clipped_sum]

        noise_std = (sigma * C) * invB
        for k in range(len(avg_grads)):
            avg_grads[k].add_(torch.randn_like(avg_grads[k]) * noise_std)

        optim.zero_grad(set_to_none=True)
        _set_grads_from_list(params, avg_grads)
        optim.step()

        loss_list.append(batch_loss / batch_valid)
        loss_x_list.append(batch_loss_x / batch_valid)
        loss_t_list.append(batch_loss_t / batch_valid)
        acc_loss_t_list.append(batch_acc_t / batch_valid)

    if len(loss_list) == 0:
        return 0.0, 0.0, 0.0, 0.0

    return (
        float(np.mean(loss_list)),
        float(np.mean(loss_x_list)),
        float(np.mean(loss_t_list)),
        float(np.mean(acc_loss_t_list)),
    )

def train_epoch_nodp(gen, loader, optim):
    """
    你的原始非DP版本（保留，便于对照）
    """
    loss_list = []
    loss_x_list = []
    loss_t_list = []
    acc_loss_t_list = []
    gen.train()

    for (x, dpt, t, y) in loader:
        x, dpt, t, y = x.to(config.device), dpt.to(config.device), t.to(config.device).view(-1), y.to(
            config.device).view(-1)
        optim.zero_grad(set_to_none=True)
        pred_x, pred_t = gen(x, dpt)
        loss_x = -pred_x[range(pred_x.size(0)), y].sum()
        loss_t = (pred_t[range(pred_t.size(0)), y] - t)
        loss_t[y == config.STOP_EDGE] = 0

        valid_nums = int((y != config.STOP_EDGE).sum().item())
        if valid_nums <= 0:
            valid_nums = 1

        loss = (loss_x + config.LAMBDA * loss_t.abs().sum()) / valid_nums
        acc_loss_t_list.append(loss_t.detach().view(dpt.size()).sum(-1).abs().mean().item())
        loss_list.append(loss.item())
        loss_x_list.append(loss_x.item() / valid_nums)
        loss_t_list.append(loss_t.abs().sum().item() / valid_nums)

        loss.backward()
        optim.step()

    return np.mean(loss_list), np.mean(loss_x_list), np.mean(loss_t_list), np.mean(acc_loss_t_list)


def train(name, model, loader, bm):
    t0 = time.time()
    print('[**%s**] with #params: %d' % (name, get_n_params(model)), flush=True)

    logger = Logger(model, bm, name)
    base_epoch = -1

    optim = torch.optim.Adam(model.parameters())

    dp_enabled = bool(getattr(config, "DP_ENABLED", False))
    if dp_enabled:
        print(
            f"[DP] Using MANUAL DP-SGD (no opacus): "
            f"noise_multiplier={config.DP_NOISE_MULTIPLIER}, "
            f"max_grad_norm={config.DP_MAX_GRAD_NORM}, delta={config.DP_DELTA}",
            flush=True
        )

    # 近似 eps 预估（用于调参）
    # sample_rate = batch_size / N_train
    # steps = epochs * (N_train / batch_size)  (约)
    N_train = getattr(config, "DP_N_TRAIN", None)
    if dp_enabled and isinstance(N_train, int) and N_train > 0:
        q = float(config.BATCH_SIZE) / float(N_train)
        steps_per_epoch = max(1, int(math.ceil(N_train / float(config.BATCH_SIZE))))
        approx_eps0 = _dp_epsilon_approx(config.DP_NOISE_MULTIPLIER, q, steps_per_epoch * int(config.EPOCHS), config.DP_DELTA)
        print(f"[DP][approx] N={N_train} q={q:.6f} steps~{steps_per_epoch*int(config.EPOCHS)} eps~{approx_eps0:.4f}", flush=True)

    for epoch in range(base_epoch + 1, config.EPOCHS):
        tepoch = time.time()

        if dp_enabled:
            stats = train_epoch_dp(model, loader, optim)
        else:
            stats = train_epoch_nodp(model, loader, optim)

        logger.log(epoch, stats, time.time() - tepoch)

        if dp_enabled and isinstance(N_train, int) and N_train > 0:
            # 每个 epoch 打一次近似 eps（趋势监控）
            q = float(config.BATCH_SIZE) / float(N_train)
            steps_per_epoch = max(1, int(math.ceil(N_train / float(config.BATCH_SIZE))))
            eps_now = _dp_epsilon_approx(
                config.DP_NOISE_MULTIPLIER,
                q,
                steps_per_epoch * (epoch + 1),
                config.DP_DELTA
            )
            print(f"[DP][approx] epoch={epoch} eps~{eps_now:.4f} delta={config.DP_DELTA}", flush=True)

        if logger.earlystop.early_stop:
            print(name, '\t', 'early stopped......', flush=True)
            break

    t1 = time.time() - t0
    print('[**%s**] Done with %.1f mins\n***********************************\n' % (name, t1 / 60), flush=True)


def main():
    settings = init()
    adjs = load_edgeadjs()
    ttts, ttts_test = load_trajs_raw()

    # 给 config 注入训练集规模（用于 eps 近似输出；不影响训练）
    try:
        config.DP_N_TRAIN = int(len(ttts[0])) if isinstance(ttts, (list, tuple)) else int(len(ttts))
    except Exception:
        pass

    loader = DataLoader(
        GenDataset(adjs, *ttts),
        batch_size=config.BATCH_SIZE,
        shuffle=True,
        pin_memory=True,
        num_workers=0,   # DP 逐样本 backward 下建议 0，少坑
    )
    bm = Benchmarker(adjs, *ttts_test)
    name = get_full_name(settings, 'mtnet')
    gen = mtnet.Model().to(config.device)
    train(name, gen, loader, bm)


if __name__ == '__main__':
    main()