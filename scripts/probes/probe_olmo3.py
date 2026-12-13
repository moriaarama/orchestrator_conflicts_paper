from huggingface_hub import HfApi
from transformers import AutoTokenizer

api = HfApi()
models = [m.id for m in api.list_models(author="allenai", search="Olmo-3") if "32B" in m.id or "Think" in m.id]
print("AllenAI Olmo-3 models:", sorted(models))

for repo in ["allenai/Olmo-3-32B-Think", "allenai/Olmo-3.1-32B-Think", "allenai/Olmo-3.1-32B-Instruct"]:
    if repo not in models and repo != "allenai/Olmo-3-32B-Think":
        continue
    tok = AutoTokenizer.from_pretrained(repo)
    print(f"\n=== {repo} ===")
    print(tok.chat_template)
