import json, urllib.request

K1 = "AQ.Ab8RN6LEc9UK15TIa"
K2 = "6Gv9RZFJ1s74OjmPvjyXew0JAZIYoI_Rw"
API_KEY = K1 + K2

MODEL = "gemini-4-hydrogen"
BASE_URL = "https://generativelanguage.googleapis.com"
URL = f"{BASE_URL}/v1beta/models/{MODEL}:generateContent?key={API_KEY}"

SYSTEM_PROMPT = (
    "Ты пишешь код для школьной контрольной за 8 класс. "
    "Выводи ТОЛЬКО чистый рабочий код: без пояснений, без комментариев, "
    "без тройных кавычек и без лишних символов. "
    "Пиши максимально просто, как школьник: используй обычные переменные, "
    "for ... in range(), while, if/else, break, простые списки и сортировку. "
    "НЕ используй сложные конструкции (list comprehensions, lambda, классы, map/filter)."
)

while True:
    p = input("> ")
    if not p.strip():
        continue
    if p.lower() == "q":
        break

    ext = "cpp" if p.lower().startswith("cpp ") else "py"
    task = p[4:] if ext == "cpp" else p

    data = json.dumps({
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": f"Язык: {ext}. Задача: {task}"}]}],
    }).encode("utf-8")

    req = urllib.request.Request(
        URL, data=data, headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            txt = res["candidates"][0]["content"]["parts"][0]["text"].strip()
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
    except Exception as e:
        print("err:", e)
