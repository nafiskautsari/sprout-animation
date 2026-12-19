# Cleans Whisper's raw word timings (build/words.json) into src/words.json:
# drops hallucinated repeats and fixes the few words it got wrong.
import json, os

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
raw = json.load(open(os.path.join(root, "build", "words.json")))

words = [w for w in raw if w["e"] - w["s"] > 0.001]            # zero-length = hallucinated repeat
words = [w for w in words if not (w["w"] == "Take" and 29.5 < w["s"] < 29.9)]
out = []
for w in words:                                                  # consecutive duplicates ("One One")
    if out and out[-1]["w"].lower().strip(".,?!") == w["w"].lower().strip(".,?!"):
        continue
    out.append(w)
for w in out:
    if w["w"] == "Ten" and 29.9 < w["s"] < 30.1:
        w["s"] = 29.84
if out[0]["w"] == "You":                                         # Whisper merged "How you"
    first = out.pop(0)
    out[:0] = [{"w": "How", "s": first["s"], "e": 0.22}, {"w": "you", "s": 0.22, "e": first["e"]}]

json.dump(out, open(os.path.join(root, "src", "words.json"), "w"), indent=1)
print(len(raw), "->", len(out), "words")
print(" ".join(w["w"] for w in out))
