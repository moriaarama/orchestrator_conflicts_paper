from huggingface_hub import HfApi
from transformers import AutoTokenizer
from vllm.model_executor.models import ModelRegistry

archs = set(ModelRegistry.get_supported_archs())
print("Total vLLM supported archs:", len(archs))

candidates = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "nvidia/Llama-3_3-Nemotron-Super-49B-v1_5",
    "nvidia/Llama-3_3-Nemotron-Super-49B-v1",
    "nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16",
    "nvidia/NVIDIA-Nemotron-Nano-12B-v2",
    "mistralai/Magistral-Small-2509",
    "mistralai/Magistral-Small-2506",
    "allenai/Olmo-3-32B-Think",
    "deepseek-ai/DeepSeek-R1-Distill-Llama-70B",
]

api = HfApi()
for repo in candidates:
    try:
        info = api.model_info(repo)
        cfg = info.config or {}
        model_archs = cfg.get("architectures") or []
        supported = any(a in archs for a in model_archs)
        print(f"OK  {repo:48} | gated={info.gated} | archs={model_archs} | vllm={supported}")
        if not info.gated and supported:
            try:
                tok = AutoTokenizer.from_pretrained(repo, trust_remote_code=True)
                ct = str(getattr(tok, "chat_template", ""))
                has_tools = "tools" in ct
                has_think = ("think" in ct.lower()) or ("thought" in ct.lower()) or ("reasoning" in ct.lower()) or ("analysis" in ct.lower())
                print(f"    tokenizer OK | tools_in_template={has_tools} | think_in_template={has_think}")
            except Exception as te:
                print(f"    tokenizer err: {te}")
    except Exception as e:
        print(f"ERR {repo:48} -> {str(e)[:90]}")
