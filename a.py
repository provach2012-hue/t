import json, urllib.request

K1 = "AQ.Ab8RN6LEc9UK15TIa"
K2 = "6Gv9RZFJ1s74OjmPvjyXew0JAZIYoI_Rw"
API_KEY = K1 + K2

MODEL = "gemini-3.8-flash"
BASE_URL = "https://generativelanguage.googleapis.com"
URL = f"{BASE_URL}/v1beta/models/{MODEL}:generateContent?key={API_KEY}"

CODE_PROMPT = (
    "Ты пишешь код для школьной контрольной за 8 класс. "
    "Выводи ТОЛЬКО чистый рабочий код: без пояснений, без комментариев, "
    "без тройных кавычек и без лишних символов. "
    "Пиши максимально просто, как школьник: используй обычные переменные, "
    "for ... in range(), while, if/else, break, простые списки и сортировку. "
    "НЕ используй сложные конструкции (list comprehensions, lambda, классы, map/filter)."
)

CHAT_PROMPT = (
    "Ты помощник на контрольной по информатике за 8 класс. "
    "Отвечай максимально коротко, понятно и по делу, без лишней воды. "
    "Если нужно сложить или перевести двоичные числа — сразу пиши ответ и краткий ход решения."
)

while True:
  p = input("> ").strip()
  if not p:
    continue
  if p.lower() == "q":
    break

  pl = p.lower()
  if pl.startswith("py "):
    ext, task, sys_p = "py", p[3:], CODE_PROMPT
    user_text = f"Язык: Python. Задача: {task}"
  elif pl.startswith("cpp "):
    ext, task, sys_p = "cpp", p[4:], CODE_PROMPT
    user_text = f"Язык: C++. Задача: {task}"
  else:
    ext, sys_p = None, CHAT_PROMPT
    user_text = p

  data = json.dumps({
      "system_instruction": {"parts": [{"text": sys_p}]},
      "contents": [{"parts": [{"text": user_text}]}],
  }).encode("utf-8")

  req = urllib.request.Request(
      URL, data=data, headers={"Content-Type": "application/json"}
  )

  try:
    with urllib.request.urlopen(req, timeout=60) as resp:
      res = json.loads(resp.read().decode("utf-8"))
      txt = res["candidates"][0]["content"]["parts"][0]["text"].strip()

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
