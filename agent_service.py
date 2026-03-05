# agent_service.py
import os
import json
import requests

import todo_service  # הקובץ שמימשת בו: get_tasks/add_task/update_task/delete_task

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "sk-xxxxx")

OPENAI_URL = "https://api.openai.com/v1/chat/completions"
MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")  # אפשר לשנות לפי מה שהמורה ביקשה

HEADERS = {
    "Authorization": f"Bearer {OPENAI_API_KEY}",
    "Content-Type": "application/json",
}

# ה-JSON שמגדיר למודל איזה "פונקציות מערכת" קיימות ומה הפרמטרים שלהן
FUNCTIONS_SPEC = {
    "functions": [
        {
            "name": "get_tasks",
            "description": "מחזיר את כל המשימות",
            "args_schema": {}
        },
        {
            "name": "add_task",
            "description": "מוסיף משימה חדשה",
            "args_schema": {"title": "string"}
        },
        {
            "name": "update_task",
            "description": "מעדכן משימה קיימת (כותרת ו/או done)",
            "args_schema": {"task_id": "int", "title": "string (optional)", "done": "bool (optional)"}
        },
        {
            "name": "delete_task",
            "description": "מוחק משימה לפי id",
            "args_schema": {"task_id": "int"}
        },
    ]
}

import time
import random
import requests

def _call_openai(messages, max_retries=6):
    last_error = None

    for attempt in range(max_retries):
        r = requests.post(
            OPENAI_URL,
            headers=HEADERS,
            json={"model": MODEL, "messages": messages}
        )

        # 429 = too many requests / quota
        if r.status_code == 429:
            # backoff: 1,2,4,8... שניות + קצת רנדומלי
            sleep_s = (2 ** attempt) + random.uniform(0.0, 0.5)
            time.sleep(sleep_s)
            last_error = r
            continue

        try:
            r.raise_for_status()
            return r.json()
        except requests.exceptions.HTTPError as e:
            # אם יש שגיאות אחרות
            raise

    # אם עדיין 429 אחרי כל הניסיונות
    if last_error is not None:
        last_error.raise_for_status()

def _safe_json_loads(text: str):
    """
    מנסה לחלץ JSON גם אם המודל עטף אותו בטקסט.
    מינימלי: מחפש את ה-{} הראשון עד האחרון.
    """
    text = text.strip()
    try:
        return json.loads(text)
    except Exception:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(text[start:end+1])
        raise

def _run_action(action: str, args: dict):
    # כאן אנחנו מחברים בין שם הפעולה שהמודל החזיר לבין todo_service בפועל
    if action == "get_tasks":
        return todo_service.get_tasks()

    if action == "add_task":
        return todo_service.add_task(args["title"])

    if action == "update_task":
        return todo_service.update_task(
            task_id=args["task_id"],
            title=args.get("title"),
            done=args.get("done"),
        )

    if action == "delete_task":
        return todo_service.delete_task(args["task_id"])

    return {"error": "Unknown action", "action": action}

def agent(query: str) -> str:
    """
    1) מבקש מהמודל לבחור פעולה + ארגומנטים (ב-JSON)
    2) מריץ את הפעולה במערכת (todo_service)
    3) מבקש מהמודל לנסח תשובה אנושית לפי התוצאה
    4) מחזיר תשובה
    """

    # --- שלב 1: ניתוב (Router) ---
    router_messages = [
        {
            "role": "system",
            "content": (
                "אתה Router. אתה מקבל בקשה של משתמש ורשימת פונקציות מערכת.\n"
                "אתה חייב להחזיר JSON בלבד, בפורמט הזה בדיוק:\n"
                "{\n"
                '  "action": "<one of: get_tasks|add_task|update_task|delete_task|respond>",\n'
                '  "args": { ... },\n'
                '  "answer": "<רק אם action=respond>"\n'
                "}\n"
                "אם המשתמש מבקש פעולה על משימות - בחר פעולה מתאימה.\n"
                "אם אפשר לענות בלי לקרוא פונקציה (למשל שאלה כללית) - השתמש action=respond."
            )
        },
        {
            "role": "user",
            "content": (
                f"USER_QUERY:\n{query}\n\n"
                f"AVAILABLE_FUNCTIONS_JSON:\n{json.dumps(FUNCTIONS_SPEC, ensure_ascii=False)}"
            )
        }
    ]

    router_resp = _call_openai(router_messages)
    router_text = router_resp["choices"][0]["message"]["content"] or ""
    decision = _safe_json_loads(router_text)

    action = decision.get("action")
    args = decision.get("args", {})
    if action == "respond":
        return decision.get("answer", "").strip()

    # --- שלב 2: הפעלת פונקציה במערכת ---
    tool_result = _run_action(action, args)

    # --- שלב 3: ניסוח תשובה אנושית ---
    final_messages = [
        {
            "role": "system",
            "content": (
                "ענה בעברית בצורה ברורה וקצרה. "
                "השתמש בתוצאת הפעולה כדי לענות למשתמש. "
                "אם יש error בתוצאה - הסבר מה הבעיה בקצרה."
            )
        },
        {"role": "user", "content": query},
        {
            "role": "assistant",
            "content": (
                f"בוצעה פעולה: {action}\n"
                f"תוצאה (JSON): {json.dumps(tool_result, ensure_ascii=False)}\n"
                "נסח תשובה למשתמש."
            )
        }
    ]

    final_resp = _call_openai(final_messages)
    return (final_resp["choices"][0]["message"]["content"] or "").strip()
