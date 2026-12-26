import webbrowser
from urllib.parse import urlparse

# أدوات JavaScript المسموحة (تنفّذ في المتصفح فقط): الاسم -> شرح الوسائط للنموذج
FRONTEND_TOOL_DOCS = {
    "point_at": '{"find": str (exact text already on the board), "x": num, "y": num}  (your pointer hand; use x,y only for drawings)',
    "ielts_reading": '{"title": str, "passage": str, "questions": [{"q": str, "options": [str] (omit for typed answers)}], "minutes": num}',
    "ielts_listening": '{"title": str, "script": str (read aloud, never shown), "questions": [{"q": str, "options": [str] (omit for typed answers)}], "minutes": num}',
    "ielts_writing": '{"task": str, "minutes": num, "min_words": num}',
    "ielts_speaking": '{"topic": str, "bullets": [str], "prep": seconds, "talk": seconds}',
    "ielts_result": '{"listening": num, "reading": num, "writing": num, "speaking": num, "overall": num, "advice": str}',
    "true_false": '{"statement": str, "answer": bool}',
    "multi_select": '{"question": str, "options": [max 6 str], "answers": [indexes]}',
    "order_items": '{"question": str, "items": [max 6 str in the correct order]}',
    "match_pairs": '{"title": str, "pairs": [max 5 [left, right]]}',
    "fill_blank": '{"sentence": "... ___ ...", "options": [2-4 str], "answer": index}',
    "sort_groups": '{"title": str, "groups": [2 str], "items": [max 8 [item, group index]]}',
    "memory_game": '{"title": str, "pairs": [max 6 [a, b]]}',
    "reveal_cards": '{"title": str, "cards": [max 6 [front, hidden]]}',
    "step_by_step": '{"title": str, "steps": [max 5 str]}  (student reveals one at a time)',
    "function_explorer": '{"title": str, "a": num, "b": num}  (student changes y = ax + b)',
    "number_pad": '{"question": str, "answer": num}',
    "find_error": '{"question": str, "parts": [max 5 str], "wrong": index}',
    "estimate_line": '{"question": str, "min": num, "max": num, "answer": num}',
    "random_question": '{"title": str, "questions": [max 10 str]}',
    "self_rating": '{"question": str}  (student rates understanding 1-5)',
    "show_slide": '{"title": str, "points": [max 4 short str], "key": str (the one rule to remember), "example": str}  (main tool for explaining; layout is automatic)',
    "write_text": '{"text": str, "x": num, "y": num, "size": num, "color": str}',
    "write_equation": '{"equation": str, "x": num, "y": num, "color": str}  (plain Unicode like x² + 3 = 7, no LaTeX)',
    "draw_shape": '{"shape": "rectangle"|"circle"|"triangle", "x": num, "y": num, "width": num, "height": num, "color": str}  (x,y = top-left)',
    "draw_line": '{"x1": num, "y1": num, "x2": num, "y2": num, "color": str}',
    "draw_arrow": '{"x1": num, "y1": num, "x2": num, "y2": num, "color": str}',
    "draw_axes": '{"x_min": num, "x_max": num, "y_min": num, "y_max": num}',
    "plot_points": '{"points": [[x, y], ...], "connect": bool, "color": str}  (axis values; call draw_axes first)',
    "draw_table": '{"rows": [[str, ...], ...], "x": num, "y": num}  (first row is the header)',
    "show_image": '{"url": "https://...", "x": num, "y": num, "width": num, "height": num}',
    "clear_board": "{}",
    # أدوات تملأ السبورة كلها ولها عنوانها
    "ask_quiz": '{"question": str, "options": [2-4 str], "answer": index from 0}  (use often to check understanding; the click arrives as "✓ option" or "✗ option")',
    "flashcard": '{"front": str, "back": str, "title": str}  (student clicks to flip)',
    "draw_steps": '{"title": str, "steps": [max 5 short str]}',
    "draw_bar_chart": '{"title": str, "labels": [str], "values": [num]}',
    "draw_pie_chart": '{"title": str, "labels": [str], "values": [num]}',
    "draw_number_line": '{"title": str, "min": num, "max": num, "marks": [num]}',
    "draw_timeline": '{"title": str, "events": [[date, label], ...]}  (max 5)',
    "draw_mind_map": '{"center": str, "branches": [max 6 str]}',
    "start_timer": '{"title": str, "seconds": num}  (for a short exercise)',
}
FRONTEND_TOOLS = set(FRONTEND_TOOL_DOCS)

# أدوات Python: الاسم -> (الدالة، الإذن المطلوب)
BACKEND_TOOLS = {}
BACKEND_TOOL_DOCS = {}


def backend_tool(name, permission=None, args="{}"):
    def register(func):
        BACKEND_TOOLS[name] = (func, permission)
        BACKEND_TOOL_DOCS[name] = args
        return func
    return register


@backend_tool("open_video", permission="url_permission_granted", args='{"url": "https://..."}')
def open_video(url):
    if urlparse(url).scheme not in ("http", "https"):
        raise ValueError("Only http/https links are allowed.")
    webbrowser.open(url)
    return "opened"


def run_tool(name, args, permissions):
    """permissions: dict مثل {"url_permission_granted": 1}"""
    args = args or {}

    if name in FRONTEND_TOOLS:
        # لا ينفَّذ هنا: الخادم يرسله للمتصفح مع الرد
        return {"target": "frontend", "tool": name, "args": args}

    if name in BACKEND_TOOLS:
        func, permission = BACKEND_TOOLS[name]
        if permission and not permissions.get(permission):
            raise PermissionError(f"Permission required: {permission}")
        return {"target": "backend", "tool": name, "result": func(**args)}

    raise ValueError(f"Unknown tool: {name}")
