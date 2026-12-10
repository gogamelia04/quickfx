# Quick FX

Adobe Premiere Pro-ს პლაგინი (`quickfx-plugin.zip`, `install.sh`). დაწვრილებით — `README.md`.

## TikTok-ის სცენარები

- TikTok-ის სცენარი ინახება `scenarios/tiktok/`-ში: ერთი სცენარი — ერთი `.md` ფაილი (ნიმუში `scenarios/tiktok/_template.md`), თუ მომხმარებელი სხვა ადგილს არ ითხოვს. თუ სცენარი მხოლოდ ჩატში რჩება, ისიც გადაეცი აგენტს, სანამ აჩვენებ.
- ყოველი ახალი ან შეცვლილი TikTok სცენარი გადაეცემა `tiktok-script-editor` აგენტს (ჰუკი ამას თვითონ შეგახსენებს); მის მოკლე ანგარიშს მომხმარებელს ქართულად გადასცემ.
- სხვა პლატფორმების (YouTube, Reels, Shorts…) სცენარები ამ აგენტს არ გადაეცემა.
- აგენტის წესების (`.claude/agents/tiktok-script-editor.md`) ყოველი ცვლილების შემდეგ გაუშვი `python3 claude-app/build.py` — ის ააწყობს Claude-ის ჩატების სკილს (`claude-app/tiktok-script-editor.zip`); მომხმარებელს უთხარი, რომ ახალი zip ხელახლა ატვირთოს.
- წესები და დეტალები: `scenarios/tiktok/README.md`.
