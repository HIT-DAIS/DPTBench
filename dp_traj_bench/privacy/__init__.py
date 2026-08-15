from .attacks import run_lia, run_mia
from .benchmark import LIAConfig, MIAConfig, run_lia_benchmark, run_mia_benchmark
from .mia_attacks import MIAttacker, available_mia_attacks, register_mia_attack

ATTACKS = {"mia": run_mia, "lia": run_lia}

def run_privacy_suite(real, synth, attacks, params_dict):
    out={}
    for a in attacks:
        out[a]=ATTACKS[a](real, synth, params_dict.get(a, {}))
    return out
