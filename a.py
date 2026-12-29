import json
import os
import subprocess
import threading
import tkinter as tk

K1 = "gsk_bUqBlG55EMx84fzErxaqWGdy"
K2 = "b3FYp4U6jlOY59BHSYulgfbL0g4H"
API_KEY = K1 + K2

URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"

CODE_PROMPT = (
    "Output ONLY raw working code. No comments, no explanations, no markdown, "
    "no backticks, no asterisks, no headers, and no extra text before or after. "
    "Format the code cleanly with proper 4-space indentation, spaces around "
    "operators (like =, +, -, ==, <, >), and clear line breaks so it is easy"
    " to read. "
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
    "For C++, always include necessary headers (#include <iostream>, <iomanip>"
    " if needed) "
    "and write standard clean code with 'using namespace std;' so it compiles"
    " cleanly. "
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


THEMES = [
    {
        "title": "Python 3.11",
        "bg": "#f0f0f0",
        "fg": "#000000",
        "box_bg": "#ffffff",
        "box_fg": "#000000",
        "btn_bg": "#e1e1e1",
        "btn_fg": "#000000",
        "font": ("Consolas", 10),
    },
    {
        "title": "Калькулятор",
        "bg": "#f3f3f3",
        "fg": "#1a1a1a",
        "box_bg": "#ffffff",
        "box_fg": "#1a1a1a",
        "btn_bg": "#e6e6e6",
        "btn_fg": "#1a1a1a",
        "font": ("Segoe UI", 10),
    },
    {
        "title": "main.py — Project",
        "bg": "#3c3f41",
        "fg": "#bbbbbb",
        "box_bg": "#2b2b2b",
        "box_fg": "#a9b7c6",
        "btn_bg": "#4c5052",
        "btn_fg": "#bbbbbb",
        "font": ("Consolas", 10),
    },
]

theme_idx = 0
history = []

root = tk.Tk()
root.geometry("480x380")
root.minsize(320, 240)
root.resizable(True, True)

mode_var = tk.StringVar(value="cpp")

top = tk.Frame(root)
top.pack(fill=tk.X, padx=4, pady=3)

r_py = tk.Radiobutton(top, text="Py", variable=mode_var, value="py")
r_cpp = tk.Radiobutton(top, text="C++", variable=mode_var, value="cpp")
r_txt = tk.Radiobutton(top, text="Txt", variable=mode_var, value="chat")
for r in (r_py, r_cpp, r_txt):
  r.pack(side=tk.LEFT)


def new_chat():
  global history
  history = []
  out_box.delete("1.0", tk.END)
  out_box.insert(tk.END, ">>> ")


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


def bind_ru_shortcuts(widget):
  def on_ctrl(event):
    if event.keycode == 67:  # C
      widget.event_generate("<<Copy>>")
      return "break"
    elif event.keycode == 86:  # V
      widget.event_generate("<<Paste>>")
      return "break"
    elif event.keycode == 88:  # X
      widget.event_generate("<<Cut>>")
      return "break"
    elif event.keycode == 65:  # A
      widget.tag_add("sel", "1.0", "end")
      return "break"

  widget.bind("<Control-KeyPress>", on_ctrl)


def apply_theme():
  t = THEMES[theme_idx]
  root.title(t["title"])
  root.configure(bg=t["bg"])
  top.configure(bg=t["bg"])
  btn_frame.configure(bg=t["bg"])
  for r in (r_py, r_cpp, r_txt):
    r.configure(
        bg=t["bg"],
        fg=t["fg"],
        selectcolor=t["box_bg"],
        activebackground=t["bg"],
        activeforeground=t["fg"],
    )
  for b in (b_clr, b_out, b_in, b_theme, b_run):
    b.configure(
        bg=t["btn_bg"],
        fg=t["btn_fg"],
        activebackground=t["bg"],
        activeforeground=t["fg"],
        relief=tk.FLAT,
        padx=6,
    )
  for box in (in_box, out_box):
    box.configure(
        bg=t["box_bg"],
        fg=t["box_fg"],
        insertbackground=t["box_fg"],
        font=t["font"],
        relief=tk.FLAT,
    )


def switch_theme():
  global theme_idx
  theme_idx = (theme_idx + 1) % len(THEMES)
  apply_theme()


b_clr = tk.Button(top, text="Clr", command=new_chat)
b_out = tk.Button(top, text="Out", command=copy_out)
b_in = tk.Button(top, text="In", command=paste_in)
b_theme = tk.Button(top, text="Вид", command=switch_theme)
for b in (b_clr, b_out, b_in, b_theme):
  b.pack(side=tk.RIGHT, padx=2)

in_box = tk.Text(root, height=4, undo=True)
in_box.pack(fill=tk.X, padx=4, pady=2)
bind_ru_shortcuts(in_box)

btn_frame = tk.Frame(root)
btn_frame.pack(fill=tk.X, padx=4, pady=2)

out_box = tk.Text(root, height=13, undo=True)
out_box.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
bind_ru_shortcuts(out_box)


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
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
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
        startupinfo=si,
    )
    raw = out.decode("utf-8", errors="ignore").strip()
    if not raw:
      result = "err: empty"
      history.pop()
    else:
      res = json.loads(raw)
      if "error" in res:
        result = f"err: {res['error']}"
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

  root.after(
      0, lambda: (out_box.delete("1.0", tk.END), out_box.insert(tk.END, result))
  )


def on_send(event=None):
  threading.Thread(target=run_request, daemon=True).start()
  return "break"


b_run = tk.Button(btn_frame, text="Run (Enter)", command=on_send)
b_run.pack(fill=tk.X)
in_box.bind("<Return>", on_send)

apply_theme()
root.mainloop()
