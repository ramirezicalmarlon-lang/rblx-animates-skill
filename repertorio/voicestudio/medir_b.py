# Mide calidad (torchaudio SQUIM: MOS, PESQ, STOI) y parecido de hablante (WavLM) -> <carpeta>/b.json. Correr con ~/.estudio/vstudio/.venv/bin/python.
import json, os, sys, glob, torch, torchaudio
from torchaudio.pipelines import SQUIM_OBJECTIVE, SQUIM_SUBJECTIVE
from transformers import AutoFeatureExtractor, WavLMForXVector
D = sys.argv[1]; R = "/home/user/rblx-animates-skill/repertorio"
torch.set_num_threads(4)
sub = SQUIM_SUBJECTIVE.get_model().eval(); obj = SQUIM_OBJECTIVE.get_model().eval()
fe = AutoFeatureExtractor.from_pretrained("microsoft/wavlm-base-plus-sv"); sv = WavLMForXVector.from_pretrained("microsoft/wavlm-base-plus-sv").eval()
def load(p):
    w, sr = torchaudio.load(p); w = w.mean(0, keepdim=True)
    return torchaudio.functional.resample(w, sr, 16000)
NMR = load(f"{R}/voces/mama.mp3")  # referencia limpia no emparejada para el MOS
def emb(w):
    x = fe(w[0].numpy(), sampling_rate=16000, return_tensors="pt")
    with torch.no_grad(): e = sv(**x).embeddings
    return torch.nn.functional.normalize(e, dim=-1)[0]
out_p = f"{D}/b.json"; out = json.load(open(out_p)) if os.path.exists(out_p) else {}
E = {}
for p in sorted(glob.glob(f"{D}/*.wav")):
    k = os.path.basename(p); q = k.split("__")[0]
    if k in out: continue
    w = load(p)
    if q not in E: E[q] = emb(load(f"{R}/voces/{q}.mp3"))
    with torch.no_grad():
        mos = float(sub(w, NMR)[0]); stoi, pesq, sisdr = [float(t[0]) for t in obj(w)]
    out[k] = {"mos": mos, "pesq": pesq, "stoi": stoi, "sisdr": sisdr, "sim": float(emb(w) @ E[q])}
    json.dump(out, open(out_p, "w"), indent=0)
print("b listo", len(out))
