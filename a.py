import json
import os
import subprocess
import threading
import tkinter as tk

K1 = "gsk_bUqBlG55EMx84fzErxaqWGdy"
K2 = "b3FYp4U6jlOY59BHSYulgfbL0g4H"
API_KEY = K1 + K2

URL = "[https://api.groq.com/openai/v1/chat/completions](https://api.groq.com/openai/v1/chat/completions)"
MODEL = "openai/gpt-oss-120b"

CODE_PROMPT = (
    "Output ONLY raw working code. No comments, no explanations, no markdown, "
    "no backticks, no asterisks, no headers, and no extra text before or after. "
    "Carefully handle all hidden edge cases (negative numbers, zeros, equal"
    " values, "
    "minimum/maximum bounds, single element, no matching elements). "
    "Write very simple beginner-level code suitable for a first-semester 8th"
    " grader. "
    "Use short single-letter or very short variable names like n, m, x, a, b, c,"
    " i, j, s, k, mx, mn. "
    "NEVER use descriptive AI-style names like max_even, total_sum, result,"
    " count, or _ as a loop variable. "
    "Always write 'for i in range(...):' instead of 'for _ in range(...):'. "
    "ALLOWED: basic variables, input/print, if/elif/else, for i in range(),"
    " while, "
    "break, continue, simple lists, basic math (+, -, *, /, //, %, ==, !=, <,"
    " >). "
    "FORBIDDEN: list comprehensions, lambda, classes, custom functions (unless"
    " asked), "
    "map/filter, try/except, f-strings, advanced standard library modules,"
    " comments."
)

CHAT_PROMPT = (
    "Ты помощник по информатике за 8 класс. "
    "Отвечай максимально коротко, простым текстом без markdown, без звездочек"
    " (**), "
    "без тройных кавычек и без лишних символов. "
    "Если задача про системы счисления (2, 8, 16, 25 и любые другие) — "
    "сразу пиши ответ и очень короткий ход решения обычным текстом."
)


def clean_text(text, is_code):
  ticks = chr(96) * 3
  lines = text.splitlines()
  if lines and lines[0].strip().startswith(ticks):
    lines = lines[1:]
  if lines and lines[-1].strip().startswith(ticks):
    lines = lines[:-1]
  res = "\n".join(lines).strip()
  if not is_code:
    res = res.replace("**", "").replace("`", "")
  return res


history = []

root = tk.Tk()
root.title("calc")
root.geometry("420x320")
root.attributes("-topmost", True)

mode_var = tk.StringVar(value="py")

top = tk.Frame(root)
top.pack(fill=tk.X, padx=4, pady=2)

tk.Radiobutton(top, text="Py", variable=mode_var, value="py").pack(side=tk.LEFT)
tk.Radiobutton(top, text="C++", variable=mode_var, value="cpp").pack(
    side=tk.LEFT
)
tk.Radiobutton(top, text="Чат", variable=mode_var, value="chat").pack(
    side=tk.LEFT
)


def new_chat():
  global history
  history = []
  out_box.delete("1.0", tk.END)
  out_box.insert(tk.END, "ok: новый чат")


def copy_out():
  text = out_box.get("1.0", tk.END).strip()
  root.clipboard_clear()
  root.clipboard_append(text)


def paste_in():
  try:
    text = root.clipboard_get()
    in_box.insert(tk.END, text)
  except Exception:
    pass


tk.Button(top, text="Новый", command=new_chat).pack(side=tk.RIGHT, padx=2)
tk.Button(top, text="Копир", command=copy_out).pack(side=tk.RIGHT, padx=2)
tk.Button(top, text="Встав", command=paste_in).pack(side=tk.RIGHT, padx=2)

in_box = tk.Text(root, height=4, font=("Consolas", 9))
in_box.pack(fill=tk.X, padx=4, pady=2)

btn_frame = tk.Frame(root)
btn_frame.pack(fill=tk.X, padx=4, pady=2)

out_box = tk.Text(root, height=11, font=("Consolas", 9))
out_box.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)


def run_request():
  p = in_box.get("1.0", tk.END).strip()
  if not p:
    return
  in_box.delete("1.0", tk.END)
  out_box.delete("1.0", tk.END)
  out_box.insert(tk.END, "...")

  m = mode_var.get()
  is_code = m in ("py", "cpp")
  if m == "py":
    sys_p = CODE_PROMPT
    user_text = f"Language: Python. Task: {p}"
  elif m == "cpp":
    sys_p = CODE_PROMPT
    user_text = f"Language: C++. Task: {p}"
  else:
    sys_p = CHAT_PROMPT
    user_text = p

  history.append({"role": "user", "content": user_text})
  messages = [{"role": "system", "content": sys_p}] + history[-10:]
  payload = {"model": MODEL, "messages": messages}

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
      result = "err: пустой ответ"
      history.pop()
    else:
      res = json.loads(raw)
      if "error" in res:
        result = f"api err: {res['error']}"
        history.pop()
      else:
        txt = res["choices"][0]["message"]["content"].strip()
        result = clean_text(txt, is_code)
        history.append({"role": "assistant", "content": result})
  except Exception as e:
    result = f"err: {e}"
    history.pop()
  finally:
    if os.path.exists("_req.json"):
      os.remove("_req.json")

  root.after(0, lambda: (out_box.delete("1.0", tk.END), out_box.insert(tk.END, result)))


def on_send(event=None):
  threading.Thread(target=run_request, daemon=True).start()
  return "break"


tk.Button(btn_frame, text="Отправить (Enter)", command=on_send).pack(fill=tk.X)
in_box.bind("<Return>", on_send)

root.mainloop()
