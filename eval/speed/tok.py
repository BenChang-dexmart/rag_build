import json,glob
from tokenizers import Tokenizer
H='/data/hf-cache/hub/'
qw=Tokenizer.from_file(glob.glob(H+'models--Qwen--Qwen3-Reranker-0.6B/snapshots/*/tokenizer.json')[0])
def n(s): return len(qw.encode(s,add_special_tokens=False).ids)
def ids(s): return qw.encode(s,add_special_tokens=False).ids
def chat(m): return ''.join(f"<|im_start|>{x['role']}\n{x['content']}<|im_end|>\n" for x in m)+'<|im_start|>assistant\n<think>\n\n</think>\n\n'
