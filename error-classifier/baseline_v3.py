import pandas as pd
import json, os, time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
MODEL = "gemini-3.5-flash-lite"
client = genai.Client()  # reads GEMINI_API_KEY

DEFINITIONS = {
    "concept": "the student does not know the concept or rule, so the answer or method is wrong",
    "calculation": "the student set up the right method or expression but got a number wrong",
    "notation": "the error comes from a symbol: <, <=, set-builder form, braces, number-set letters",
    "misread": "the answer is correct for a DIFFERENT question than the one asked",
    "incomplete": "everything written is correct, but part of the answer is missing",
}
RULES = """
Decide in this order:
1. Is everything written correct but something missing? incomplete.
2. Is the mistake about reading or writing a mathematical symbol? notation.
3. Is the method right and only the arithmetic wrong? calculation.
4. Is there clear evidence the student answered a different question? misread.
5. Otherwise: concept. It is the most common type. If unsure, choose concept, not misread.
"""
LABELS = list(DEFINITIONS)
COLS = ["question", "student_answer", "correct_answer", "student_reason"]

def show(row):
    return "\n".join(f"{c}: {row[c]}" for c in COLS if isinstance(row[c], str))

test = pd.read_excel("data.xlsx", sheet_name="test", dtype=str)
shots = pd.read_excel("data.xlsx", sheet_name="few_shot", dtype=str)

SYSTEM = ("You classify a student's math error. Labels:\n"
          + "\n".join(f"- {k}: {v}" for k, v in DEFINITIONS.items())
          + "\n" + RULES + "\nReply with the label only.\n\nExamples:\n\n"
          + "\n\n".join(f"{show(r)}\nlabel: {r['error_type']}" for _, r in shots.iterrows()))

def predict(row):
    res = client.models.generate_content(
        model=MODEL, contents=show(row) + "\nlabel:",
        config=types.GenerateContentConfig(system_instruction=SYSTEM))
    text = (res.text or "").strip().lower()
    return text if text in LABELS else "invalid"

# Saved after every row, so a rate-limit error loses nothing: just run again.
CACHE = f"cache_v3_{MODEL}.json"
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
matrix.to_csv("confusion_matrix_v3.csv")
test.to_csv("predictions_v3.csv", index=False, encoding="utf-8-sig")
