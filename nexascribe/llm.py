import os
import requests

class LLMEngine:
    def __init__(self, api_key=None, provider="auto"):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("OPENAI_API_KEY")
        self.provider = provider

    def generate_response(self, prompt, retrieved_chunks):
        # Format context from chunks
        if not retrieved_chunks:
            context_str = "No relevant transcript context found for this query."
        else:
            context_blocks = []
            for c in retrieved_chunks:
                context_blocks.append(f"--- Source: [{c['title']}] ---\n{c['text']}")
            context_str = "\n\n".join(context_blocks)

        system_instruction = (
            "You are NexaScribe AI Studio, an expert podcast and YouTube knowledge assistant (similar to NotebookLM). "
            "Answer the user's question accurately based strictly on the provided transcript sources. "
            "Cite source titles clearly when referring to specific information. "
            "Use clear markdown formatting, bullet points, and headings."
        )

        # Check if Gemini API key available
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
                res = requests.post(url, json=payload, timeout=20)
                if res.status_code == 200:
                    data = res.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        text = candidates[0]["content"]["parts"][0]["text"]
                        return text
            except Exception as e:
                print(f"[LLMEngine] Gemini API error: {e}")

        # Fallback: High-Quality RAG Extractive Synthesizer
        return self._extractive_fallback_response(prompt, retrieved_chunks)

    def generate_studio_tool(self, tool_type, retrieved_chunks):
        """Generates Studio tools like Audio Summary Script, Key Takeaways, Study Guide, FAQ."""
        if not retrieved_chunks:
            return "No transcript data available to generate Studio insights. Please ingest a channel first."

        context_str = "\n".join([c['text'] for c in retrieved_chunks[:10]])

        if tool_type == "summary":
            prompt = "Generate a comprehensive 3-paragraph executive summary of the podcast channel topics."
        elif tool_type == "takeaways":
            prompt = "Extract top 10 key actionable takeaways, insights, and lessons from these transcripts."
        elif tool_type == "guide":
            prompt = "Create a detailed Study Guide with key terms, concepts, and discussion questions."
        elif tool_type == "faq":
            prompt = "Generate a 5-question Frequently Asked Questions (FAQ) list with detailed answers."
        else:
            prompt = "Synthesize key insights from the transcripts."

        return self.generate_response(prompt, retrieved_chunks)

    def _extractive_fallback_response(self, prompt, retrieved_chunks):
        if not retrieved_chunks:
            return "❌ **No relevant transcripts found.** Try ingesting a channel URL first."

        lines = []
        lines.append("### 🧠 NexaScribe Knowledge Studio Synthesis\n")
        lines.append(f"Based on **{len(retrieved_chunks)} relevant transcript sections** across the channel:\n")

        for idx, chunk in enumerate(retrieved_chunks, 1):
            lines.append(f"#### {idx}. 📌 [{chunk['title']}] (Relevance Score: {chunk['score']})")
            lines.append(f"> *\"{chunk['text'][:350]}...\"*\n")

        lines.append("\n> 💡 *Note: To enable full LLM generative synthesis, provide a `GEMINI_API_KEY` in the UI Settings.*")
        return "\n".join(lines)
