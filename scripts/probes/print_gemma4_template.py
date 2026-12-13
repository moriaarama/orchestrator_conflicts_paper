from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("google/gemma-4-31B-it")
print(tok.chat_template[3000:])
print("\n=== SPECIAL TOKENS ===")
print("eos_token:", tok.eos_token, tok.eos_token_id)
for tid in [1, 50, 106]:
    print(tid, "->", repr(tok.decode([tid])))
