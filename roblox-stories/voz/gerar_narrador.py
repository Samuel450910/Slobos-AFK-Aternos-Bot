"""narrador da versao 2. uso: gerar_narrador.py MODELO textos.json pasta ; json = {nome: [texto, descricao da voz, semente]}"""
import sys, time, json, torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4); m = Qwen3TTSModel.from_pretrained(sys.argv[1], device_map='cpu', dtype=torch.float32)
for k, (txt, voz, seed) in json.load(open(sys.argv[2])).items():
    torch.manual_seed(seed); t = time.time(); w, sr = m.generate_voice_design(text=txt, language='Portuguese', instruct=voz)
    sf.write(f'{sys.argv[3]}/{k}.wav', w[0], sr); print(k, len(w[0])/sr, 's de audio em', round(time.time()-t), 's', flush=True)
