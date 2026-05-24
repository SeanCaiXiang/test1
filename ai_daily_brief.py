#!/usr/bin/env python3
"""
AI Daily Brief - fetches top AI news and sends a digest email via Gmail.
Requires: ANTHROPIC_API_KEY, GMAIL_USER, GMAIL_APP_PASSWORD env vars.
"""

import os
import smtplib
import sys
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import anthropic

RECIPIENT = "caixiang007@gmail.com"
SEARCH_PROMPT = """Today is {today}. You are an AI news curator. Use your web search tool to find the
top 7-10 AI/ML news stories from the past 24 hours. Focus on:
- Major model releases or announcements (OpenAI, Anthropic, Google, Meta, etc.)
- Significant research papers or breakthroughs
- Industry news, funding rounds, or policy developments
- Notable open-source releases

After searching, write a concise daily brief in this format:

## AI Daily Brief — {today}

### Top Stories
1. **[Headline]** — [2-3 sentence summary with key details]
2. ...

### Quick Hits
- [Short item]
- ...

### Worth Reading
- [Link title]: [one-line description]
- ...

Keep the tone informative and neutral. No fluff."""


def build_brief(today: str) -> str:
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        tools=[{"type": "web_search_20250305", "name": "web_search"}],
        messages=[
            {
                "role": "user",
                "content": SEARCH_PROMPT.format(today=today),
            }
        ],
    )

    # Extract the final text response
    text_parts = [block.text for block in response.content if hasattr(block, "text")]
    return "\n".join(text_parts)


def send_email(subject: str, body_md: str) -> None:
    gmail_user = os.environ["GMAIL_USER"]
    gmail_password = os.environ["GMAIL_APP_PASSWORD"]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = gmail_user
    msg["To"] = RECIPIENT

    # Plain text fallback + HTML version
    plain = body_md
    html = md_to_html(body_md)

    msg.attach(MIMEText(plain, "plain"))
    msg.attach(MIMEText(html, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_user, gmail_password)
        server.sendmail(gmail_user, RECIPIENT, msg.as_string())


def md_to_html(md: str) -> str:
    """Minimal markdown-to-HTML for the brief (no extra deps)."""
    lines = md.split("\n")
    html_lines = []
    in_list = False

    for line in lines:
        if line.startswith("### "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f"<h3>{line[4:]}</h3>")
        elif line.startswith("## "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f"<h2>{line[3:]}</h2>")
        elif line.startswith("- "):
            if not in_list:
                html_lines.append("<ul>")
                in_list = True
            content = _inline(line[2:])
            html_lines.append(f"<li>{content}</li>")
        elif line.startswith(tuple(f"{i}." for i in range(1, 20))):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            content = _inline(line.split(". ", 1)[-1])
            html_lines.append(f"<p><b>{line.split('.')[0]}.</b> {content}</p>")
        elif line.strip() == "":
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append("<br>")
        else:
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f"<p>{_inline(line)}</p>")

    if in_list:
        html_lines.append("</ul>")

    body = "\n".join(html_lines)
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
           max-width: 680px; margin: 0 auto; padding: 24px; color: #1a1a1a; }}
    h2 {{ color: #0f172a; border-bottom: 2px solid #e2e8f0; padding-bottom: 8px; }}
    h3 {{ color: #334155; margin-top: 20px; }}
    li {{ margin-bottom: 6px; }}
    a {{ color: #2563eb; }}
  </style>
</head>
<body>
{body}
</body>
</html>"""


def _inline(text: str) -> str:
    import re
    # Bold
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    # Links
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', text)
    return text


def main():
    today = date.today().isoformat()
    print(f"Building AI brief for {today}...")
    brief = build_brief(today)
    subject = f"AI Daily Brief — {today}"
    print("Sending email...")
    send_email(subject, brief)
    print(f"Brief sent to {RECIPIENT}")


if __name__ == "__main__":
    for var in ("ANTHROPIC_API_KEY", "GMAIL_USER", "GMAIL_APP_PASSWORD"):
        if not os.environ.get(var):
            print(f"Error: {var} environment variable not set", file=sys.stderr)
            sys.exit(1)
    main()
