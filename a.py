import json
import subprocess
import os

K1 = "gsk_bUqBlG55EMx84fzErxaqWGdy"
K2 = "b3FYp4U6jlOY59BHSYulgfbL0g4H"
API_KEY = K1 + K2

URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"

CODE_PROMPT = (
    "Output ONLY raw working code. No comments, no explanations, no markdown "
    "backticks, and no extra text before or after the code. "
    "Carefully handle all hidden edge cases (negative numbers, zeros, equal values, "
    "minimum/maximum bounds, single element, no matching elements). "
    "Write very simple beginner-level code suitable for a first-semester 8th grader. "
    "Use short single-letter or very short variable names like n, m, x, a, b, c, i, j, s, k, mx, mn. "
    "NEVER use descriptive AI-style names like max_even, total_sum, result, count, or _ as a loop variable. "
    "Always write 'for i in range(...):' instead of 'for _ in range(...):'. "
    "ALLOWED: basic variables, input/print, if/elif/else, for i in range(), while, "
    "break, continue, simple lists, basic math (+, -, *, /, //, %, ==, !=, <, >). "
    "FORBIDDEN: list comprehensions, lambda, classes, custom functions (unless asked), "
    "map/filter, try/except, f-strings, advanced standard library modules, comments."
)

CHAT_PROMPT = (
    "Ты помощник по информатике за 8 класс. "
    "Отвечай коротко и по делу, без лишней воды. "
    "Если задача про системы счисления (включая 2, 8, 16, 25 и любые другие) — "
    "сразу пиши точный ответ и очень краткий ход решения."
)

def clean_code(text):
    ticks = chr(96) * 3
    lines = text.splitlines()
    if lines and lines[0].strip().startswith(ticks):
        lines = lines[1:]
    if lines and lines[-1].strip().startswith(ticks):
        lines = lines[:-1]
    return "\n".join(lines).strip()

history = []
last_mode = None

while True:
    p = input("> ").strip()
    if not p:
        continue
    if p.lower() == "q":
        break
    if p.lower() == "c":
        history = []
        last_mode = None
        print("ok: контекст очищен")
        continue

    pl = p.lower()
    if pl.startswith("py "):
        last_mode = "code"
        sys_p = CODE_PROMPT
        user_text = f"Language: Python. Task: {p[3:]}"
    elif pl.startswith("cpp "):
        last_mode = "code"
        sys_p = CODE_PROMPT
        user_text = f"Language: C++. Task: {p[4:]}"
    else:
        if last_mode == "code":
            sys_p = CODE_PROMPT
        else:
            sys_p = CHAT_PROMPT
        user_text = p

    history.append({"role": "user", "content": user_text})
    messages = [{"role": "system", "content": sys_p}] + history[-10:]

    payload = {
        "model": MODEL,
        "messages": messages,
    }

    with open("_req.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)

    try:
        out = subprocess.check_output(
            [
                "curl",
                "-s",
                "-X",
                "POST",
                URL,
                "-H",
                "Content-Type: application/json",
                "-H",
                f"Authorization: Bearer {API_KEY}",
                "-d",
                "@_req.json",
            ],
            timeout=60,
        )
        raw = out.decode("utf-8", errors="ignore").strip()
        if not raw:
            print("err: пустой ответ")
            history.pop()
            continue
        res = json.loads(raw)
        if "error" in res:
            print("api err:", res["error"])
            history.pop()
            continue
        txt = res["choices"][0]["message"]["content"].strip()
        if last_mode == "code":
            txt = clean_code(txt)

        history.append({"role": "assistant", "content": txt})
        print("\n" + txt + "\n")
    except Exception as e:
        print("err:", e)
        history.pop()
    finally:
        if os.path.exists("_req.json"):
            os.remove("_req.json")
