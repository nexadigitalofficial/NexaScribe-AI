import os
import requests
from .utils import clean_turkish_text

class LLMEngine:
    def __init__(self, api_key=None, provider="auto"):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("OPENAI_API_KEY")

    def generate_response(self, prompt, retrieved_chunks):
        prompt = clean_turkish_text(prompt)
        if not retrieved_chunks:
            context_str = "No relevant transcript context found for this query."
        else:
            context_blocks = []
            for c in retrieved_chunks:
                context_blocks.append(f"--- Source: [{c['title']}] ---\n{c['text']}")
            context_str = "\n\n".join(context_blocks)

        system_instruction = (
            "You are NexaScribe AI Studio, an expert podcast and YouTube knowledge assistant (similar to NotebookLM). "
            "Answer the user's question accurately in Turkish or English based strictly on the provided transcript sources. "
            "Cite source titles clearly when referring to specific information. "
            "Use clear markdown formatting, bullet points, bold highlights, and clean typography."
        )

        gemini_key = self.api_key or os.environ.get("GEMINI_API_KEY")
        if gemini_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
                payload = {
                    "contents": [{
                        "parts": [
                            {"text": f"{system_instruction}\n\n[CONTEXT]\n{context_str}\n\n[USER QUESTION]\n{prompt}"}
                        ]
                    }]
                }
                res = requests.post(url, json=payload, timeout=25)
                if res.status_code == 200:
                    data = res.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        text = candidates[0]["content"]["parts"][0]["text"]
                        return clean_turkish_text(text)
            except Exception as e:
                print(f"[LLMEngine] Gemini API error: {e}")

        # Fallback: High-Quality RAG Extractive Synthesizer
        return self._extractive_fallback_response(prompt, retrieved_chunks)

    def generate_studio_tool(self, tool_type, retrieved_chunks):
        if not retrieved_chunks:
            return "No transcript data available to generate Studio insights. Please ingest a channel first."

        context_str = "\n".join([c['text'] for c in retrieved_chunks[:10]])

        if tool_type == "summary":
            prompt = "Kanaldaki öne çıkan konular hakkında kapsamlı bir Yönetici Özeti (Executive Summary) ve tema analizi hazırlat."
        elif tool_type == "takeaways":
            prompt = "Bu transkriptlerden çıkarılabilecek en önemli 10 kritik dersi (Key Actionable Takeaways) maddeler halinde listele."
        elif tool_type == "guide":
            prompt = "Bu kanal içeriği için kavramlar, terimler ve tartışma soruları içeren detaylı bir Çalışma Rehberi (Study Guide) oluştur."
        elif tool_type == "faq":
            prompt = "Kanal konularıyla ilgili Sıkça Sorulan 5 Soru (FAQ) ve detaylı yanıtlarını oluştur."
        elif tool_type == "audio_overview":
            prompt = "NotebookLM tarzında iki sunucunun (Sunucu A ve Sunucu B) bu podcast kanalını eğlenceli ve derinlemesine tartıştığı 2 dakikalık bir 'Audio Overview' sesli diyalog taslağı (Podcast Dialogue Script) yaz."
        else:
            prompt = "Transkriptlerden kilit bilgileri ve analizleri sentezle."

        return self.generate_response(prompt, retrieved_chunks)

    def _extractive_fallback_response(self, prompt, retrieved_chunks):
        if not retrieved_chunks:
            return "❌ **Hiçbir ilgili transkript bulunamadı.** Lütfen geçerli bir kanal URL'si girin."

        lines = []
        lines.append("### 🧠 NexaScribe Knowledge Studio Sentezi\n")
        lines.append(f"Kanal genelindeki **{len(retrieved_chunks)} ilgili transkript bölümüne** dayanarak:\n")

        for idx, chunk in enumerate(retrieved_chunks, 1):
            yt_link = f"([Videoyu İzle 🔗]({chunk['youtube_url']}))" if chunk.get('youtube_url') else ""
            lines.append(f"#### {idx}. 📌 **{chunk['title']}** {yt_link} *(Skor: {chunk['score']})*")
            lines.append(f"> *\"{chunk['text'][:400]}...\"*\n")

        lines.append("\n> 💡 *Not: Tam üretken yapay zeka yanıtları almak için Ayarlar menüsünden `GEMINI_API_KEY` ekleyebilirsiniz.*")
        return "\n".join(lines)
