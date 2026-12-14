import pandas as pd
import json, os, time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
MODEL = "gemini-3.5-flash-lite"
client = genai.Client()  # reads GEMINI_API_KEY

DEFINITIONS = {
    "concept": "the student does not know the concept or rule",
    "calculation": "the method is right but the arithmetic is wrong",
    "notation": "a mathematical symbol was misunderstood or miswritten",
    "misread": "the student answered something other than what was asked",
    "incomplete": "the approach is right but the answer is partial",
}
LABELS = list(DEFINITIONS)
COLS = ["question", "student_answer", "correct_answer"]

def show(row):
    return "\n".join(f"{c}: {row[c]}" for c in COLS)

test = pd.read_excel("data.xlsx", sheet_name="test", dtype=str)
shots = pd.read_excel("data.xlsx", sheet_name="few_shot", dtype=str)

SYSTEM = ("You classify a student's math error. Labels:\n"
          + "\n".join(f"- {k}: {v}" for k, v in DEFINITIONS.items())
          + "\nReply with the label only.\n\nExamples:\n\n"
          + "\n\n".join(f"{show(r)}\nlabel: {r['error_type']}" for _, r in shots.iterrows()))

def predict(row):
    res = client.models.generate_content(
        model=MODEL, contents=show(row) + "\nlabel:",
        config=types.GenerateContentConfig(system_instruction=SYSTEM))
    text = (res.text or "").strip().lower()
    return text if text in LABELS else "invalid"

# Saved after every row, so a rate-limit error loses nothing: just run again.
CACHE = f"cache_{MODEL}.json"
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
for _, r in test.iterrows():
    if r["id"] not in cache:
        cache[r["id"]] = predict(r)
        with open(CACHE, "w") as f:
            json.dump(cache, f)
        print(len(cache), r["id"], cache[r["id"]])
        time.sleep(7)
test["predicted"] = test["id"].map(cache)
test["ok"] = test["predicted"] == test["error_type"]

unseen = test[test["question_in_examples"] == "no"]
for name, d in (("all", test), ("unseen questions", unseen)):
    print(f"{name}: n={len(d)}  accuracy={d['ok'].mean():.1%}  "
          f"always-concept={(d['error_type'] == 'concept').mean():.1%}")

matrix = pd.crosstab(test["error_type"], test["predicted"])
print(matrix)
matrix.to_csv("confusion_matrix.csv")
test.to_csv("predictions.csv", index=False, encoding="utf-8-sig")
