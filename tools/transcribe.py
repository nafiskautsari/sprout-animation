# Word-level timestamps for the VO, saved to build/words.json
#   python tools/transcribe.py                                   # vo.mp3 + VO_PLAIN.txt -> build/words.json
#   python tools/transcribe.py vo-crash-2008.mp3 scripts/crash_2008/VO_PLAIN.txt build/crash2008_words.json
import json, os, sys, whisper

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(root, "build"), exist_ok=True)
vo, script_path, out = (sys.argv[1:4] + ["vo.mp3", "VO_PLAIN.txt", os.path.join("build", "words.json")][len(sys.argv[1:4]):])
script = open(os.path.join(root, script_path), encoding="utf-8").read()

model = whisper.load_model("base")
res = model.transcribe(os.path.join(root, vo), word_timestamps=True,
                       language="en", initial_prompt=script[:800])
words = [{"w": w["word"].strip(), "s": round(w["start"], 3), "e": round(w["end"], 3)}
         for seg in res["segments"] for w in seg["words"]]
json.dump(words, open(os.path.join(root, out), "w"), indent=1)
for w in words:
    print(f'{w["s"]:6.2f} {w["e"]:6.2f} {w["w"]}')
