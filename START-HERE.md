# Astra ka pehla render

1. Python 3.12 aur FFmpeg install kar lo. Terminal mein `ffmpeg -version` aur `ffprobe -version` dono chalne chahiye.
2. Windows par **Start-Windows.cmd** kholo. Mac ya Linux par isi folder mein `python3 start.py` chalao. Pehli baar packages download honge.
3. **Voiceover** tab mein apni WAV ya MP3 select karo. Hindi, Urdu ya English choose karo. Agar news ya storytelling mein languages mix hain to Auto try karo. **Add transcript** se apni TXT, SRT, VTT ya JSON file laga sakte ho.
4. **World** mein subject aur **All styles** mein look choose karo. **Plan only** dabao. Recording ke bina apni script ke liye Kokoro chahiye to pehle `python start.py --kokoro` chalao aur Narration mein Kokoro select karo. Automatic voice eSpeak hai, jo draft ke liye useful hai.
5. **Edit storyboard** mein har shot suno. Camera, focus aur sound set karo. **Render storyboard** se MP4 nikalo. Agar pehle hi sab decide hai to seedha **Render film** use karo.
6. **Topic** ka local planner sirf six sample stories mein se select karta hai. Nayi script aur scene ke liye [planner setup](docs/DIRECTOR.md) dekho. Custom world mein AI 50 assets ko arrange aur animate kar sakta hai. Local test ke liye Script mein examples/wind.txt ka text paste karo, Custom choose karo aur examples/wind.json upload karo.

## GitHub

Release ZIP mein original Git history aur Astra ki commits `Astra.bundle` mein hain. Agar tum apni linked repo par ye exact version publish karna chahte ho, Git install karke **Publish-Windows.cmd** ya `python scripts/publish.py` use karo. Ye normally tumhara local Git login use karega. Agar fresh GITHUB_TOKEN environment mein pehle se available hai to use sirf usi GitHub repo ke liye use karega. Token ko chat, code ya ZIP mein mat likho. Purana exposed token revoke kar do.

Publisher ZIP ki saved commit push karega. Baad mein apne edits ke liye Git clone mein nayi commit banao. Bundle ko independently check karna ho to `python scripts/publish.py --check` use karo.
