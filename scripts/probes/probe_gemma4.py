import os
import subprocess
import sys

print("=== PYTHON & PACKAGES ===")
import torch, transformers, vllm
print("Python:", sys.version.split()[0])
print("Torch:", torch.__version__, "CUDA:", torch.version.cuda)
print("Transformers:", transformers.__version__)
print("vLLM:", vllm.__version__)

# Check vLLM model registry for gemma4
try:
    from vllm.model_executor.models import ModelRegistry
    supported = [m for m in ModelRegistry.get_supported_archs() if "gemma" in m.lower()]
    print("vLLM Gemma archs:", supported)
except Exception as e:
    print("ModelRegistry check err:", e)

print("\n=== DISK & CACHE ===")
for p in [os.path.expanduser("~"), "$HOME/.cache"]:
    if os.path.exists(p):
        out = subprocess.check_output(["df", "-h", p], text=True)
        print(out.strip())

hf_hub = os.path.expanduser("~/.cache/huggingface/hub")
if os.path.exists(hf_hub):
    print("Cached models:", sorted([d for d in os.listdir(hf_hub) if d.startswith("models--")]))

print("\n=== SLURM CLUSTER STATUS ===")
for cmd in [["sinfo", "-p", "nlp", "-N", "-o", "%N %P %G %t %m %C"], ["squeue", "-p", "nlp", "-o", "%.10i %.15u %.12j %.8T %.10M %.18R"]]:
    try:
        print(subprocess.check_output(cmd, text=True).strip())
    except Exception as e:
        print("cmd err:", cmd, e)

print("\n=== GEMMA 4 TOKENIZER & CONFIG CHECK ===")
from huggingface_hub import HfApi
api = HfApi()
for cand in ["google/gemma-4-31B-it", "google/gemma-4-31b-it"]:
    try:
        info = api.model_info(cand)
        print("Found HF model:", info.id, "gated:", info.gated, "pipeline:", info.pipeline_tag)
        repo_id = info.id
        break
    except Exception as e:
        print("Check", cand, "->", e)
        repo_id = None

if repo_id:
    from huggingface_hub import hf_hub_download
    for fn in ["config.json", "generation_config.json"]:
        try:
            fp = hf_hub_download(repo_id, fn)
            print(f"--- {fn} ---")
            print(open(fp).read()[:1500])
        except Exception as e:
            print(fn, "err:", e)
    try:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(repo_id, trust_remote_code=True)
        msgs = [
            {"role": "system", "content": "You are a triage assistant."},
            {"role": "user", "content": "Patient has headache. Give decision."},
        ]
        tool = {
            "type": "function",
            "function": {
                "name": "check_medical_records",
                "description": "Look up records.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "source": {"type": "string", "enum": ["vitals", "exam", "labs", "history"]},
                        "query": {"type": "string"},
                    },
                    "required": ["source", "query"],
                },
            },
        }
        for kw in [{"enable_thinking": True}, {"thinking": True}, {}]:
            try:
                rendered = tok.apply_chat_template(msgs, tools=[tool], tokenize=False, add_generation_prompt=True, **kw)
                print(f"--- RENDERED WITH {kw} ---")
                print(repr(rendered))
                break
            except Exception as e:
                print(f"render {kw} err:", e)
        print("--- CHAT TEMPLATE SNIPPET ---")
        ct = str(getattr(tok, "chat_template", ""))
        print(ct[:3500])
    except Exception as e:
        print("Tokenizer load err:", e)
