import sys,time,torch,soundfile as sf,json
torch.set_num_threads(4)
from qwen_tts import Qwen3TTSModel
m=Qwen3TTSModel.from_pretrained(sys.argv[1],device_map="cpu",dtype=torch.float32)
V="Voz masculina jovem adulta brasileira, sotaque do Brasil (São Paulo), timbre médio levemente grave. Narrador de histórias de suspense e mistério no YouTube: natural, envolvente, íntimo, contando uma experiência real e assustadora que viveu, com tensão na voz."
L=json.load(open(sys.argv[2]));out=sys.argv[3]
for k,(txt,extra,seed) in L.items():
    torch.manual_seed(seed);t=time.time()
    w,sr=m.generate_voice_design(text=txt,language="Portuguese",instruct=V+" "+extra)
    sf.write(f"{out}/{k}.wav",w[0],sr);print(k,len(w[0])/sr,'s audio em',round(time.time()-t),'s',flush=True)
