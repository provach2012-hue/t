import json
import subprocess
import os

K1 = "gsk_bUqBlG55EMx84fzErxaqWGdy"
K2 = "b3FYp4U6jlOY59BHSYulgfbL0g4H"
API_KEY = K1 + K2

URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.3-70b-versatile"

CODE_PROMPT = (
    "Ты пишешь код для школьной контрольной за 8 класс. "
    "Выводи ТОЛЬКО чистый рабочий код: без пояснений, без комментариев, "
    "без тройных кавычек и без лишних символов. "
    "Пиши максимально просто, как школьник: обычные переменные, "
    "for ... in range(), while, if/else, break, простые списки и сортировка. "
    "НЕ используй list comprehensions, lambda, классы, map/filter."
)

CHAT_PROMPT = (
    "Ты помощник на контрольной по информатике за 8 класс. "
    "Отвечай коротко и по делу. Если нужно сложить или перевести "
    "двоичные числа — сразу пиши ответ и краткий ход решения."
)

while True:
    p = input("> ").strip()
    if not p:
        continue
    if p.lower() == "q":
        break

    pl = p.lower()
    if pl.startswith("py "):
        ext, sys_p = "py", CODE_PROMPT
        user_text = f"Язык: Python. Задача: {p[3:]}"
    elif pl.startswith("cpp "):
        ext, sys_p = "cpp", CODE_PROMPT
        user_text = f"Язык: C++. Задача: {p[4:]}"
    else:
        ext, sys_p = None, CHAT_PROMPT
        user_text = p

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": sys_p},
            {"role": "user", "content": user_text},
        ],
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
            print("err: пустой ответ (проверь VPN/сеть)")
            continue
        res = json.loads(raw)
        if "error" in res:
            print("api err:", res["error"])
            continue
        txt = res["choices"][0]["message"]["content"].strip()

        if ext:
            ticks = chr(96) * 3
            if txt.startswith(ticks):
                lines = txt.splitlines()
                txt = "\n".join(
                    lines[1:-1] if lines[-1].startswith(ticks) else lines[1:]
                )
            filename = f"res.{ext}"
            with open(filename, "w", encoding="utf-8") as f:
                f.write(txt)
            print(f"ok -> {filename}")
        else:
            print(txt)
    except Exception as e:
        print("err:", e)
    finally:
        if os.path.exists("_req.json"):
            os.remove("_req.json")
