import pandas as pd

def _trim_to_stop(tokens, stop_id=0):
    # trim at first stop_id, keep stop
    out = []
    for x in tokens:
        out.append(int(x))
        if int(x) == stop_id:
            break
    if not out:
        out = [stop_id]
    if out[-1] != stop_id:
        out.append(stop_id)
    return out

def load_mtnet_trajs_csv(path, stop_id=0, sep=None):
    """
    trajs_demo.csv: whitespace separated fixed length rows.
    returns: rawA = list[pd.DataFrame] each with columns traj_id,pos,tok
    """
    rawA = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            toks = line.split() if sep is None else line.split(sep)
            toks = _trim_to_stop(toks, stop_id=stop_id)
            df = pd.DataFrame({
                "traj_id": i,
                "pos": list(range(len(toks))),
                "tok": toks
            })
            rawA.append(df)
    return rawA

def load_mtnet_syn_txt(path, stop_id=0):
    """
    syn_trajs_m*.txt: each row variable length ends with 0.
    """
    rawA = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            toks = line.split()
            toks = _trim_to_stop(toks, stop_id=stop_id)
            df = pd.DataFrame({
                "traj_id": i,
                "pos": list(range(len(toks))),
                "tok": list(map(int, toks))
            })
            rawA.append(df)
    return rawA

def seq_len(df, stop_id=0):
    # number of non-stop tokens (or include stop depends)
    toks = df["tok"].tolist()
    if toks and toks[-1] == stop_id:
        return max(0, len(toks)-1)
    return len(toks)
