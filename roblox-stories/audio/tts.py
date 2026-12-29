import sys,time,torch,soundfile as sf
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(3)
B='/tmp/claude-0/s/214345447216/scratchpad/audio/raw/'
NARR="""Nessa escola, cada sala tinha uma regra diferente... e quem desobedecesse, poderia nunca mais voltar.

Na primeira sala, ninguém podia falar. Mas o amigo de Decorar acabou fazendo exatamente o que não deveria.

Na segunda sala, ninguém podia sentar. E o amigo de Decorar estava prestes a cometer outro erro.

Na terceira sala, todos precisavam copiar os movimentos do professor. Mas ele começou a agir de um jeito muito estranho.

Mas na última sala, existia uma regra que ninguém jamais tinha conseguido cumprir.

Naquele momento, Decorar percebeu que aquela escola escondia algo muito pior do que regras."""
J={
'narr':(NARR,"Adult male Brazilian professional storyteller, around 35 years old, deep warm baritone, crystal clear diction, native Brazilian Portuguese accent from São Paulo. Speaks VERY FAST with almost no pauses, energetic and dynamic, engaging viral YouTube Shorts narration full of suspense and curiosity, studio quality recording."),
'amigo1':("Ah, isso deve ser brincadeira!","Goofy Brazilian teenage boy, high-pitched, funny, careless and laughing, energetic cartoon voice, native Brazilian Portuguese."),
"amigo2":("Ah... ah... ATCHIIIM!","Goofy Brazilian teenage boy, high-pitched, trying to hold back a sneeze, gasping, then sneezing explosively and loudly, comedic cartoon voice."),
"amigo3":("Ha ha ha ha ha!","Goofy Brazilian teenage boy, high-pitched, laughing out loud uncontrollably, comedic cartoon voice."),
"dec1":("LEVANTA! LEVANTA!","Brazilian young man, 18 years old, medium pitch, shouting loudly in panic, desperate and urgent, native Brazilian Portuguese."),
'dec2':("Cara, fica quieto!","Brazilian young man, 18 years old, medium pitch, desperate, nervous, urgent, panicking, native Brazilian Portuguese."),
'prof1':("Silêncio!","Old stern Brazilian male teacher, very deep, cold and authoritative voice, commanding, native Brazilian Portuguese."),
'prof2':("Você pode olhar agora.","Mysterious sinister Brazilian man, very deep, slow, calm and cold voice, almost whispering, creepy, native Brazilian Portuguese."),
'prof3':("Finalmente... alguém conseguiu chegar até aqui.","Mysterious sinister Brazilian man, very deep, slow, calm and cold voice, creepy satisfied smile, native Brazilian Portuguese."),
}
m=Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign",device_map="cpu",dtype=torch.float32)
for a in sys.argv[1:]:
    k,seed=a.split(':'); torch.manual_seed(int(seed)); t=time.time()
    w,sr=m.generate_voice_design(text=J[k][0],instruct=J[k][1],language="Portuguese")
    sf.write(f'{B}{k}_{seed}.wav',w[0],sr); print(k,seed,round(len(w[0])/sr,2),'s took',round(time.time()-t,1),flush=True)
