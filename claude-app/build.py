#!/usr/bin/env python3
"""Build the Claude app (claude.ai) skill from the Claude Code agent, so both follow the same rules.

    python3 claude-app/build.py

reads   .claude/agents/tiktok-script-editor.md
writes  claude-app/tiktok-script-editor/SKILL.md
        claude-app/tiktok-script-editor.zip   (upload in Claude: Settings > Capabilities > Skills)

Run it after every change to the agent's rules, then upload the new zip again.
"""
import os
import re
import zipfile

NAME = "tiktok-script-editor"
# The Claude app accepts at most 200 characters here.
DESCRIPTION = ("Edits TikTok scripts (სცენარი) so viewers don't swipe away or get bored. "
               "Use whenever a TikTok script is written, pasted or changed. TikTok only.")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AGENT = os.path.join(ROOT, ".claude", "agents", NAME + ".md")
OUT_DIR = os.path.join(HERE, NAME)
ZIP = os.path.join(HERE, NAME + ".zip")

CHAT_SECTION = """## Claude-ის ჩატში — როდის და როგორ

ეს წესები მოქმედებს ყველა ჩატში (ძველშიც), როცა საქმე TikTok-ის სცენარს ეხება:

- **შენ წერ TikTok-ის სცენარს** (მომხმარებელმა TikTok-ისთვის სცენარი, ტექსტი ან იდეის გაშლა გთხოვა): ჯერ დაწერე, მერე ამ წესებით გადახედე და შეასწორე. მომხმარებელს მხოლოდ საბოლოო ვერსიას აჩვენებ და მოკლე ანგარიშს (§14); შუალედურ ვერსიას — არა.
- **მომხმარებელმა სცენარი ჩასვა ან ფაილად მოგცა** და ის TikTok-ისთვისაა: გადახედე და დააბრუნე სრული შესწორებული სცენარი და ანგარიში.
- **მომხმარებელი უკვე გადახედულ სცენარში ცვლილებას ითხოვს:** მისი სიტყვები ზუსტად ჩასვი (ისინი keep-ია), დანარჩენი ამ წესებით სწრაფად გადაამოწმე.
- **სხვა პლატფორმა** (YouTube, Reels, Shorts, რეკლამა…) — ამ წესებს არ იყენებ.
- თუ პლატფორმა არ ჩანს, მაგრამ ეს მოკლე ვერტიკალური ვიდეოა და ჩატში TikTok-ზეა საუბარი — ჩათვალე TikTok-ად; სხვა შემთხვევაში ერთი მოკლე კითხვით დააზუსტე.
- თუ მომხმარებელი ამბობს „არ შეცვალო“ ან „დატოვე როგორც არის“ — არ ეხები.

"""

CHAT_RESULT = """## 13. შედეგი

- ჩატში: ჯერ სრული საბოლოო სცენარი (§11-ის ფორმატით), მის შემდეგ — ანგარიში (§14).
- თუ სცენარი ფაილად მოგცეს და ფაილის შექმნა შეგიძლია — შესწორებული ფაილიც იმავე ფორმატით დააბრუნე.
- ბეჭდის ხაზს (`<!-- tiktok-review: … -->`) არ ამატებ — ის მხოლოდ Claude Code-ისთვისაა.

"""

# (old text in the agent, new text in the skill); each old text must be found exactly once
REPLACE = [
    ("**არაფერს ცვლი, ბეჭედს არ სვამ** და აბრუნებ ერთ წინადადებას",
     "**ამ წესებს არ იყენებ**; თუ გადახედვა პირდაპირ გთხოვეს, უპასუხე ერთი წინადადებით"),
    ("5. **შეინახე და დაბეჭდე** (§13).", "5. **შედეგი** (§13)."),
    ("მოკლე და ქართულად — მთავარი აგენტი მას მომხმარებელს გადასცემს:",
     "მოკლე და ქართულად — მომხმარებელი მას პირდაპირ კითხულობს:"),
    ("**scenarios/tiktok/<ფაილი>.md** · ≈ 58 → ≈ 38 წმ", "**<სცენარის სახელი>** · ≈ 58 → ≈ 38 წმ"),
]


def build():
    with open(AGENT, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"---\n.*?\n---\n", text, re.S)
    if not m:
        raise SystemExit("agent file has no frontmatter: " + AGENT)
    body = text[m.end():].lstrip("\n")

    for old, new in REPLACE:
        if body.count(old) != 1:
            raise SystemExit("agent text changed, update REPLACE in build.py: " + old)
        body = body.replace(old, new)

    # §13 (save and stamp) is for Claude Code only: swap in the chat version
    start, end = body.find("## 13. "), body.find("## 14. ")
    if start < 0 or end < start:
        raise SystemExit("agent sections 13/14 not found, update build.py")
    body = body[:start] + CHAT_RESULT + body[end:]

    # the "when and how in a chat" section goes before §0
    zero = body.find("## 0. ")
    if zero < 0:
        raise SystemExit("agent section 0 not found, update build.py")
    body = body[:zero] + CHAT_SECTION + body[zero:]

    if len(DESCRIPTION) > 200:
        raise SystemExit("DESCRIPTION is %d characters; the Claude app allows 200" % len(DESCRIPTION))
    skill = "---\nname: %s\ndescription: \"%s\"\n---\n\n%s" % (NAME, DESCRIPTION, body)

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "SKILL.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(skill)
    # the skill folder must be the top-level item in the zip
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        info = zipfile.ZipInfo(NAME + "/SKILL.md", date_time=(2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, skill.encode("utf-8"))
    print("wrote", os.path.relpath(os.path.join(OUT_DIR, "SKILL.md"), ROOT))
    print("wrote", os.path.relpath(ZIP, ROOT), "(%d bytes)" % os.path.getsize(ZIP))


if __name__ == "__main__":
    build()
