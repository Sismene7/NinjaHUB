"""Roda DENTRO do ambiente do Chatterbox (data/modelos/chatterbox/.venv), não importa o autoclips.

Lê um JSON {"falas": [{"texto", "saida"}], "referencia": wav|null, "exagero", "cfg"} e grava um .wav por fala,
carregando o modelo uma vez só. Imprime "OK <n>" a cada fala para o AutoClips mostrar o andamento.
"""
import json
import sys

import torch
import torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS


def main(pedido_json: str) -> None:
    pedido = json.loads(open(pedido_json, encoding="utf-8").read())
    dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
    modelo = ChatterboxMultilingualTTS.from_pretrained(device=dispositivo)
    for i, f in enumerate(pedido["falas"], 1):
        wav = modelo.generate(f["texto"], language_id="pt", audio_prompt_path=pedido.get("referencia"),
                              exaggeration=pedido.get("exagero", 0.4), cfg_weight=pedido.get("cfg", 0.5))
        ta.save(f["saida"], wav, modelo.sr)
        print(f"OK {i} {modelo.sr}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
