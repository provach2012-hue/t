import ctypes
import json
import os
import subprocess
import threading
import tkinter as tk

K1 = "gsk_bUqBlG55EMx84fzErxaqWGdy"
K2 = "b3FYp4U6jlOY59BHSYulgfbL0g4H"
API_KEY = K1 + K2

URL = "https://uelox.serveousercontent.com/"
MODEL = "openai/gpt-oss-120b"

CODE_PROMPT = (
    "Output ONLY raw working code. No comments, no explanations, no markdown, "
    "no backticks, no asterisks, no headers, and no extra text before or after. "
    "Before answering, carefully think through ALL hidden edge cases: "
    "negative numbers, zeros, all equal values, single element (N=1), and"
    " bounds. "
    "Format cleanly with proper 4-space indentation and spaces around operators. "
    "Write very simple beginner-level code suitable for a first-semester 8th"
    " grader. "
    "Use ONLY simple short variable names WITHOUT underscores: n, m, x, y, a, b,"
    " c, i, j, k, s, f, cnt, mn, mx, sm, avg, tmp, prev, cur. "
    "NEVER use underscores in variable names (no min_val, max_val, sum_even,"
    " cur_len, etc.) and NEVER use weird names like 'tokens'. "
    "In Python: NEVER use 'None', 'is None', 'map()', 'ord()', '.strip()', list"
    " comprehensions, lambda, f-strings, or try/except. "
    "For digits of a number, use simple 'while n > 0:' with 'n % 10' and"
    " 'n // 10'. "
    "Use simple integer flags (like f = 0 or f = 1) or read the first element"
    " before the loop instead of None. "
    "To read a list of ints in Python, use simple: s = input().split() and a"
    "To read several numbers on one line in Python, ALWAYS use one line like 'a, b, c = map(int, input().split())' "
    "(or 's = input().split()' and convert them), instead of separate 'input()' calls for each variable. "
    " normal 'for i in range(n):' loop. "
    "In C++: ALWAYS start every program with:\n"
    "#include <iostream>\n"
    "#include <iomanip>\n"
    "using namespace std;\n\n"
    "int main() {\n"
    "Use plain 'cin' and 'cout' (NEVER 'std::cin' or 'std::cout'). "
    "Use ONLY basic types: 'int', 'double', 'bool', 'char', 'string'. "
    "ALWAYS write words 'and' and 'or' instead of '&&' and '||'. "
    "NEVER use '&&', '||', 'long long', 'unsigned long long', '#include"
    " <vector>', 'vector', 'push_back', 'reserve', "
    "'#include <bits/stdc++.h>', 'ios::sync_with_stdio', 'cin.tie', 'LLONG_MIN',"
    " 'LLONG_MAX', "
    "defensive checks like 'if (!(cin >> n))', ternary operator '? :', or"
    " '++i'. "
    "Always use plain arrays (like 'int a[100005];') or solve without arrays, "
    "use 'i++', simple 'cin >> ...;', regular if/else, and ALWAYS write 'return"
    "In C++: declare variables of the same type on ONE line (e.g. 'double s, v1, v2;') "
    "and read them in ONE 'cin' statement (e.g. 'cin >> s >> v1 >> v2;'). "
    "NEVER write separate declarations or separate 'cin >>' lines for each variable. "
    " 0;' at the end of main() "
    "and whenever exiting main() early."
)

CHAT_PROMPT = (
    "Ты помощник по информатике за 8 класс. "
    "Отвечай максимально коротко, простым текстом без markdown, без звездочек"
    " (**), "
    "без тройных кавычек и без лишних символов. "
    "Перед ответом обязательно перепроверяй вычисления. "
    "Если задача про системы счисления (2, 8, 16, 25, 27 и любые другие) — "
    "сразу пиши ответ и очень короткий ход решения обычным текстом. "
    "ОБЯЗАТЕЛЬНО убирай незначащие нули в конце дробной части (например, пиши"
    " 1011,0001 вместо 1011,00010)."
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
is_hidden = False

root = tk.Tk()
root.title("Python 3.11")
root.geometry("480x380")
root.minsize(320, 240)
root.resizable(True, True)


def toggle_window():
  global is_hidden
  if is_hidden:
    root.deiconify()
    root.lift()
    is_hidden = False
  else:
    root.withdraw()
    is_hidden = True


def panic_exit():
  if os.path.exists("_req.json"):
    try:
      os.remove("_req.json")
    except Exception:
      pass
  os._exit(0)


root.protocol("WM_DELETE_WINDOW", toggle_window)


# Глобальные горячие клавиши: Alt + Z (скрыть/показать), Alt + X (полностью закрыть)
def hotkey_loop():
  user32 = ctypes.windll.user32
  VK_MENU = 0x12  # Alt
  VK_Z = 0x5A     # Z (Я)
  VK_X = 0x58     # X (Ч)
  was_z = False
  while True:
    alt = (user32.GetAsyncKeyState(VK_MENU) & 0x8000) != 0
    z = (user32.GetAsyncKeyState(VK_Z) & 0x8000) != 0
    x = (user32.GetAsyncKeyState(VK_X) & 0x8000) != 0
    if alt and x:
      panic_exit()
    if alt and z and not was_z:
      root.after(0, toggle_window)
    was_z = alt and z
    threading.Event().wait(0.05)


threading.Thread(target=hotkey_loop, daemon=True).start()

mode_var = tk.StringVar(value="cpp")
deep_var = tk.BooleanVar(value=False)

top = tk.Frame(root)
top.pack(fill=tk.X, padx=4, pady=3)


def new_chat():
  global history
  history = []
  out_box.delete("1.0", tk.END)
  out_box.insert(tk.END, ">>> ")


tk.Radiobutton(
    top, text="Py", variable=mode_var, value="py", command=new_chat
).pack(side=tk.LEFT)
tk.Radiobutton(
    top, text="C++", variable=mode_var, value="cpp", command=new_chat
).pack(side=tk.LEFT)
tk.Radiobutton(
    top, text="Txt", variable=mode_var, value="chat", command=new_chat
).pack(side=tk.LEFT)
tk.Checkbutton(top, text="D", variable=deep_var).pack(side=tk.LEFT, padx=4)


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


def send_error():
  m = mode_var.get()
  cur = in_box.get("1.0", tk.END).strip()
  if m in ("py", "cpp"):
    if cur:
      msg = (
          f"Ошибка компилятора или теста: {cur}. Исправь код. "
          "Используй #include <iostream>, #include <iomanip>, using namespace"
          " std;, "
          "and/or вместо &&/||, без std::, long long и vector, только"
          " int/double/bool и return 0;."
      )
    else:
      msg = (
          "Ошибка или не проходит скрытый тест. Перепроверь крайние случаи "
          "(отрицательные, нули, одинаковые, N=1) и исправь код: "
          "using namespace std;, and/or вместо &&/||, без std::, long long и"
          " vector."
      )
  else:
    msg = (
        "Ответ неверный. Перепроверь вычисления внимательно шаг за шагом и дай"
        " правильный ответ."
    )
  in_box.delete("1.0", tk.END)
  in_box.insert(tk.END, msg)
  on_send()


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


tk.Button(top, text="Q", command=panic_exit).pack(side=tk.RIGHT, padx=2)
tk.Button(top, text="Clr", command=new_chat).pack(side=tk.RIGHT, padx=2)
tk.Button(top, text="Err", command=send_error).pack(side=tk.RIGHT, padx=2)
tk.Button(top, text="Out", command=copy_out).pack(side=tk.RIGHT, padx=2)
tk.Button(top, text="In", command=paste_in).pack(side=tk.RIGHT, padx=2)

in_box = tk.Text(root, height=4, font=("Consolas", 10), undo=True)
in_box.pack(fill=tk.X, padx=4, pady=2)
bind_ru_shortcuts(in_box)

btn_frame = tk.Frame(root)
btn_frame.pack(fill=tk.X, padx=4, pady=2)

out_box = tk.Text(root, height=13, font=("Consolas", 10), undo=True)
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
  effort = "high" if deep_var.get() else "medium"
  payload = {
      "model": MODEL,
      "messages": messages,
      "reasoning_effort": effort,
  }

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


tk.Button(btn_frame, text="Run (Enter)", command=on_send).pack(fill=tk.X)
in_box.bind("<Return>", on_send)

root.mainloop()
