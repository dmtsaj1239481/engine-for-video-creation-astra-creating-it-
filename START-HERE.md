# Astra ka pehla render

1. Python 3.12 aur FFmpeg install kar lo. Terminal mein `ffmpeg -version` aur `ffprobe -version` dono chalne chahiye.
2. Windows par **Start-Windows.cmd** kholo. Mac ya Linux par isi folder mein `python3 start.py` chalao. Pehli baar packages download honge.
3. **Voiceover** tab mein apni WAV ya MP3 select karo. Hindi, Urdu ya English choose karo. Agar news ya storytelling mein languages mix hain to Auto try karo. **Add transcript** se apni TXT, SRT, VTT ya JSON file laga sakte ho.
4. **World** mein subject aur **All styles** mein look choose karo. **Plan only** dabao. Recording ke bina apni script ke liye Kokoro chahiye to pehle `python start.py --kokoro` chalao aur Narration mein Kokoro select karo. Automatic voice eSpeak hai, jo draft ke liye useful hai.
5. **Edit storyboard** mein har shot suno. Camera, focus aur sound set karo. **Render storyboard** se MP4 nikalo. Agar pehle hi sab decide hai to seedha **Render film** use karo.
6. **Topic** ka local planner sirf six sample stories mein se select karta hai. Nayi script aur scene ke liye [planner setup](docs/DIRECTOR.md) dekho. Custom world mein AI 50 assets ko arrange aur animate kar sakta hai. Local test ke liye Script mein examples/wind.txt ka text paste karo, Custom choose karo aur examples/wind.json upload karo.

## PO ANOYA aur Google Colab

[Colab notebook](https://colab.research.google.com/github/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/blob/main/notebooks/PO-ANOYA.ipynb) kholo. Story select karo aur **Runtime → Run all** dabao. Download mode mein ready MP4 aayegi. Rebuild mode mein selected story ke assets aur voice download hote hain aur naya MP4 encode hota hai. Token ki zaroorat nahi hai.

**A01** ke andar Japanese voice, baarish, moving camera, gold pin aur umbrella ke 3D shots hain. Baaki 7 videos voice ke saath storyboard reviews hain. [Sab MP4s](https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/archive/refs/tags/po-anoya-edits-v1.zip) ya [poori repository](https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-/archive/refs/heads/main.zip) download kar sakte ho.

GitHub ZIP mein Git history nahi aati. Development ke liye `git clone https://github.com/dmtsaj1239481/engine-for-video-creation-astra-creating-it-.git` use karo. Purane offline bundle ke publish tools sirf us purane bundle ke liye hain. Credentials kabhi chat ya repository mein mat likho.
