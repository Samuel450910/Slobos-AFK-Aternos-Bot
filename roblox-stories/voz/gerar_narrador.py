"""Narrador da versao 2, em duas etapas locais:
1) Piper pt_BR-faber (voz brasileira treinada em dados CC0) le uma frase de referencia, que garante o sotaque do Brasil;
2) Qwen3-TTS Base le o roteiro com essa voz, com entonacao mais viva.
uso: gerar_narrador.py pt_BR-faber-medium.onnx PASTA_DO_QWEN3_TTS_BASE pasta_de_saida"""
import sys, wave, torch, soundfile as sf
from piper import PiperVoice, SynthesisConfig
from qwen_tts import Qwen3TTSModel
REF = "Mas ontem à noite, na cidade grande, o rapaz descobriu uma verdade impressionante! Existe uma passagem escondida atrás da parede. E dizem que lá dentro tudo é diferente, e muito perigoso..."
# 'Décorar' e so para a pronuncia sair clara; a legenda mostra Decorar
FALAS = [("Nesse mundo, o Décorar não pode sair da cidade dele!", 203), ("Existe uma barreira gigantesca em volta de tudo... e dizem que lá fora, é muito perigoso!", 120), ("Mas ontem à noite, ele encontrou uma passagem escondida em um beco... e decidiu descobrir o que existia do outro lado.", 77),
         ("Quando ele atravessou, encontrou outra cidade. Ela era exatamente igual à dele... só que não tinha absolutamente ninguém!", 78), ("Foi então que ele viu várias marcas nas paredes. Parecia que alguma coisa andava de cabeça para baixo.", 79), ("E quando ele percebeu o que estava no teto... saiu correndo!", 80),
         ("Mas aquela coisa conseguia seguir ele por qualquer parede!", 81), ("O Décorar achou que tinha conseguido escapar... até encontrar uma sala cheia de câmeras!", 212), ("Mas quando ele olhou para cima... o monstro já tinha chegado antes dele!", 83)]
onnx, base, out = sys.argv[1:4]
with wave.open(out+'/ref.wav', 'wb') as f: PiperVoice.load(onnx).synthesize_wav(REF, f, syn_config=SynthesisConfig(length_scale=.95))
x, sr = sf.read(out+'/ref.wav'); torch.set_num_threads(4); m = Qwen3TTSModel.from_pretrained(base, device_map='cpu', dtype=torch.float32); p = m.create_voice_clone_prompt(ref_audio=(x.astype('float32'), sr), ref_text=REF)
for i, (t, s) in enumerate(FALAS): torch.manual_seed(s); w, r = m.generate_voice_clone(text=t, language='Portuguese', voice_clone_prompt=p); sf.write(f'{out}/fala{i+1}.wav', w[0], r); print(i+1, round(len(w[0])/r, 1), 's', flush=True)
