"""Starter snippets. The editor fills these; nothing is executed."""

TEMPLATES = {
    "python": "def solve():\n    pass\n",
    "javascript": "function solve() {\n  \n}\n",
    "java": "class Solution {\n    public void solve() {\n    }\n}\n",
    "sql": "SELECT 1;\n",
}


def template_for(language: str) -> str:
    return TEMPLATES.get((language or "python").lower(), TEMPLATES["python"])
