"""Turn a trained model into the one file the app uses, and set its chances so that they mean what they say.
The setting uses two-wheelers the model never trained on: Indian "check" pictures and the practice town that was kept out.
usage: 28_pack_rider_model.py NAME [--fit-from OTHER]   (a final model has nothing kept out, so it borrows the setting of its twin)"""
import importlib, json, sys
import numpy as np, torch
from safetensors.torch import save_file
from scipy.optimize import minimize
from helmetgauge.riders import ASKS, WEIGHTS, RiderModel, together
from PIL import Image
T = importlib.import_module("27_train_rider_model")

def pack(name, fit, out):
    d = torch.load(f"local/rider/{name}.pt", weights_only=True); from transformers import AutoConfig
    c = AutoConfig.from_pretrained(f"facebook/dinov2-{d['base']}").to_dict(); c = {k: c[k] for k in ("hidden_size", "num_hidden_layers", "num_attention_heads", "mlp_ratio", "image_size", "patch_size", "layerscale_value", "qkv_bias", "layer_norm_eps", "use_swiglu_ffn", "hidden_act")}
    save_file({k: v.contiguous() for k, v in d["state"].items()}, str(out), metadata=dict(size=str(d["size"]), low=str(d.get("low", .74)), config=json.dumps(c), fit=json.dumps(np.round(fit, 4).tolist())))

def fit_chances(W):
    """For each question: chance = squash((a + more * log(looks)) * z + b). Found on each source with equal weight."""
    out = np.tile([1.0, 0.0, 0.0], (7, 1)); raw = np.tile([1.0, 0.0, 0.0], (7, 1)); logit = lambda p: np.log(p / (1 - p))
    Y = [T.target(l) for l, _, _ in W]; src = np.array([s for _, s, _ in W]); n = np.array([len(z) for _, _, z in W]); M = np.array([[logit(np.clip(together(z, raw)[a], 1e-6, 1 - 1e-6)) for a in ASKS] for _, _, z in W])
    for j in range(7):
        k = np.array([k[j] for _, k in Y]) > 0; y = np.array([y[j] for y, _ in Y])
        if min((y[k] > .5).sum(), (y[k] < .5).sum()) < 15: continue
        w = np.array([1 / max(1, (src[k] == s).sum()) for s in src[k]]); w /= w.sum(); L = np.log(n[k])
        def loss(t): z = (t[0] + t[1] * L) * M[k, j] + t[2]; return (w * (np.logaddexp(0, z) - y[k] * z)).sum() + 1e-3 * (t[1] ** 2 + (t[0] - 1) ** 2)
        out[j] = minimize(loss, [1, 0, 0]).x
    return out

if __name__ == "__main__":
    name = sys.argv[1]
    if "--fit-from" in sys.argv: fit = np.array(json.load(open(f"local/rider/{sys.argv[sys.argv.index('--fit-from') + 1]}_fit.json")))
    else:
        pack(name, np.tile([1.0, 0.0, 0.0], (7, 1)), f"local/rider/{name}.safetensors"); m = RiderModel(f"local/rider/{name}.safetensors"); W = {}
        R = [r | dict(src=s) for s in ("india", "myanmar") for r in json.load(open(f"local/crops/{s}.json")) if r.get("part") == "check" or s == "myanmar" and r["group"].startswith("NyaungU")]
        for a in range(0, len(R), 128):
            for r, z in zip(R[a:a + 128], m([(Image.open(f"local/crops/{r['src']}/{r['file']}").convert("RGB"), r["box"]) for r in R[a:a + 128]])): W.setdefault((r["src"], r["who"]), (r["label"], r["src"], []))[2].append(z)
        W = [(l, s, np.array(z)) for l, s, z in W.values()]; fit = fit_chances(W); json.dump(fit.tolist(), open(f"local/rider/{name}_fit.json", "w")); print(np.round(fit, 2))
        from sklearn.metrics import roc_auc_score
        for s in ("india", "myanmar"):
            for j, a in enumerate(ASKS):
                q = [(T.target(l), together(z, fit)[a]) for l, t, z in W if t == s]; y = np.array([t[0][j] for t, _ in q]); k = np.array([t[1][j] for t, _ in q]) > 0; p = np.array([p for _, p in q]); y, p = y[k], p[k]; h = (y == 0) | (y == 1); Y, P = y[h], p[h]
                if len(set(Y)) > 1: print(f"{s:8s}{a:12s} AUC {roc_auc_score(Y, P):.3f} at half: finds {(P[Y > 0] > .5).mean():.3f} passes {(P[Y == 0] <= .5).mean():.3f} | true {y.mean():.3f} says {p.mean():.3f} n{len(y)}")
    pack(name, fit, WEIGHTS); print("wrote", WEIGHTS, round(WEIGHTS.stat().st_size / 1e6, 1), "MB")
